/**
 * Tela principal: "Para onde você vai?"
 *
 * 1. Mapa com as regiões coloridas pela disponibilidade, os estacionamentos e os reportes.
 * 2. O motorista escolhe o destino (busca, favorito, recente ou toque longo) e vê a chance.
 * 3. "Ir para lá" inicia a viagem; perto do destino (ou em "Cheguei") o app pergunta se conseguiu.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Alert, Linking, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import MapView, { Marker, Polygon, UrlTile, type LongPressEvent } from 'react-native-maps';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ChancePanel } from '@/components/chance-panel';
import { FeedbackModal, type FeedbackMode } from '@/components/feedback-modal';
import { Icon } from '@/components/icon';
import { LotBadge, lotFeeText, lotName, ParkingLotRow } from '@/components/parking-lot-row';
import { ReportCard } from '@/components/report-card';
import { ReportModal } from '@/components/report-modal';
import { SearchBar } from '@/components/search-bar';
import { Banner, BottomSheet, Button, IconButton } from '@/components/ui';
import { useCityData } from '@/hooks/use-city-data';
import { useUserLocation } from '@/hooks/use-user-location';
import { api } from '@/lib/api';
import { distanceMeters, formatDistance, polygonsFromGeometry } from '@/lib/geo';
import { haptics } from '@/lib/haptics';
import { cancelReminder, onReminderTapped, scheduleFeedbackReminder } from '@/lib/notifications';
import { colors, FONT_SCALE_MAX, levels, radius, reportKinds, shadow, space, type } from '@/lib/theme';
import type { AvailabilityProperties, Destination, ParkingLot, PlaceKind, ReportKind, Trip } from '@/lib/types';

/** Distância para considerar que o motorista chegou ao destino. */
const ARRIVAL_RADIUS_M = 150;
/** Centro inicial (Ouro Branco-MG) até a cidade carregar da API. */
const DEFAULT_CENTER = { latitude: -20.5208, longitude: -43.6928 };
const LEGEND = ['high', 'medium', 'low', 'insufficient'] as const;

export default function MapScreen() {
  const insets = useSafeAreaInsets();
  const mapRef = useRef<MapView>(null);
  const { city, regions, availability, reports, lots, error, refresh, regionAvailability, updateReport } =
    useCityData();
  const { position, status: locationStatus } = useUserLocation();

  const [destination, setDestination] = useState<Destination | null>(null);
  /** undefined = consultando; null = destino fora das regiões. */
  const [destRegionId, setDestRegionId] = useState<number | null | undefined>(undefined);
  const [nearby, setNearby] = useState<ParkingLot[]>([]);
  const [trip, setTrip] = useState<Trip | null>(null);
  const [starting, setStarting] = useState(false);
  const [feedbackMode, setFeedbackMode] = useState<FeedbackMode | null>(null);
  const [regionInfo, setRegionInfo] = useState<AvailabilityProperties | null>(null);
  const [reporting, setReporting] = useState(false);
  const [selectedReportId, setSelectedReportId] = useState<number | null>(null);
  const selectedReport = reports.find((r) => r.id === selectedReportId) ?? null;

  const reminderId = useRef<string | null>(null);
  const arrivalHandled = useRef(false);
  const tripFinished = useRef(false);

  const chanceContext = {
    windowMinutes: availability?.window_minutes ?? 60,
    dayTypeLabel: availability?.day_type_label,
    hour: availability?.local_hour,
  };
  const loadingCity = !city && !error;
  const noLocation = locationStatus === 'denied' || locationStatus === 'unavailable';

  // Centraliza na cidade quando ela carrega.
  useEffect(() => {
    if (city && !trip && !destination) {
      mapRef.current?.animateToRegion(
        { latitude: city.latitude, longitude: city.longitude, latitudeDelta: 0.05, longitudeDelta: 0.05 },
        600,
      );
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [city]);

  const loadDestinationDetails = useCallback(async (d: Destination) => {
    setDestRegionId(undefined);
    setNearby([]);
    const [region, lotsNear] = await Promise.allSettled([
      api.locateRegion(d.latitude, d.longitude),
      api.nearbyParkingLots(d.latitude, d.longitude),
    ]);
    setDestRegionId(region.status === 'fulfilled' ? region.value.id : null);
    setNearby(lotsNear.status === 'fulfilled' ? lotsNear.value : []);
  }, []);

  // Retoma uma viagem em andamento (app fechado, notificação tocada...).
  useEffect(() => {
    api
      .currentTrip()
      .then((t) => {
        if (!t) return;
        setTrip(t);
        const d = {
          latitude: t.destination_latitude,
          longitude: t.destination_longitude,
          label: t.destination_label ?? t.region_name ?? 'Destino',
        };
        setDestination(d);
        loadDestinationDetails(d);
        arrivalHandled.current = t.status === 'arrived';
      })
      .catch(() => {});
  }, [loadDestinationDetails]);

  // Tocar no lembrete abre a pergunta do feedback.
  useEffect(() => onReminderTapped(() => setFeedbackMode('trip')), []);

  // Detecção de chegada (app aberto): perto do destino, registra a chegada e pergunta.
  useEffect(() => {
    if (!trip || trip.status !== 'active' || !position || arrivalHandled.current) return;
    const d = distanceMeters(position, { latitude: trip.destination_latitude, longitude: trip.destination_longitude });
    if (d <= ARRIVAL_RADIUS_M) {
      arrivalHandled.current = true;
      markArrived();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [position, trip]);

  async function chooseDestination(d: Destination) {
    setRegionInfo(null);
    setSelectedReportId(null);
    setDestination(d);
    mapRef.current?.animateToRegion({ ...d, latitudeDelta: 0.012, longitudeDelta: 0.012 }, 500);
    await loadDestinationDetails(d);
  }

  async function onLongPress(e: LongPressEvent) {
    if (trip) return;
    haptics.select();
    const { latitude, longitude } = e.nativeEvent.coordinate;
    chooseDestination({ latitude, longitude, label: 'Local escolhido no mapa' });
    try {
      const place = await api.geocodeReverse(latitude, longitude);
      setDestination((cur) => (cur && cur.latitude === latitude ? { ...cur, label: place.label } : cur));
    } catch {
      /* mantém o rótulo genérico */
    }
  }

  function clearDestination() {
    setDestination(null);
    setDestRegionId(undefined);
    setNearby([]);
  }

  async function startTrip() {
    if (!destination) return;
    haptics.tap();
    setStarting(true);
    try {
      const t = await api.startTrip(destination.latitude, destination.longitude, destination.label);
      setTrip(t);
      setDestRegionId(t.region_id);
      setNearby(t.nearby_parking_lots);
      arrivalHandled.current = false;
      tripFinished.current = false;
      await cancelReminder(reminderId.current);
      reminderId.current = await scheduleFeedbackReminder(t.id, destination.label);
    } catch (e) {
      haptics.error();
      Alert.alert('Não foi possível iniciar', (e as Error).message);
    } finally {
      setStarting(false);
    }
  }

  async function markArrived() {
    if (!trip) return;
    try {
      setTrip(await api.arrive(trip.id));
    } catch {
      /* a chegada é opcional; segue para a pergunta */
    }
    setFeedbackMode('trip');
  }

  function confirmCancel() {
    if (!trip) return;
    Alert.alert('Cancelar viagem?', 'Você não vai responder se conseguiu estacionar.', [
      { text: 'Voltar', style: 'cancel' },
      {
        text: 'Cancelar viagem',
        style: 'destructive',
        onPress: async () => {
          try {
            await api.cancelTrip(trip.id);
          } catch {
            /* ignora: a viagem expira sozinha */
          }
          await cancelReminder(reminderId.current);
          reminderId.current = null;
          setTrip(null);
          clearDestination();
        },
      },
    ]);
  }

  async function answer(found: boolean) {
    const before = await api.progress().catch(() => null);
    const gps = position
      ? { latitude: position.latitude, longitude: position.longitude, accuracy_m: position.accuracy ?? undefined }
      : undefined;
    if (feedbackMode === 'trip') {
      if (!trip) throw new Error('Nenhuma viagem em andamento.');
      await api.feedback(trip.id, found, gps);
      await cancelReminder(reminderId.current);
      reminderId.current = null;
      tripFinished.current = true;
    } else {
      if (!position) throw new Error('Ative a localização para contribuir.');
      await api.contribute(position.latitude, position.longitude, found, position.accuracy ?? undefined);
    }
    haptics.success();
    refresh();
    const after = await api.progress().catch(() => null);
    return { before, after };
  }

  function closeFeedback() {
    setFeedbackMode(null);
    if (tripFinished.current) {
      tripFinished.current = false;
      setTrip(null);
      clearDestination();
    }
  }

  async function submitReport(kind: ReportKind, note?: string) {
    if (!position) {
      Alert.alert('Ative a localização', 'O reporte usa a sua posição atual.');
      throw new Error('sem localização');
    }
    try {
      const rep = await api.createReport(kind, position.latitude, position.longitude, note);
      haptics.success();
      Alert.alert(
        rep.merged ? 'Já tinham avisado' : 'Obrigado pelo aviso!',
        rep.merged
          ? 'Alguém já reportou isso aqui perto. Contamos o seu como confirmação.'
          : 'Outros motoristas vão ver o aviso no mapa.',
      );
      refresh();
    } catch (e) {
      haptics.error();
      Alert.alert('Não foi possível reportar', (e as Error).message);
      throw e;
    }
  }

  function saveFavorite() {
    if (!destination) return;
    const save = async (kind: PlaceKind, name?: string) => {
      try {
        const place = await api.savePlace({
          kind,
          name,
          label: destination.label,
          latitude: destination.latitude,
          longitude: destination.longitude,
        });
        haptics.success();
        Alert.alert('Salvo!', `"${place.name}" aparece ao tocar na busca.`);
      } catch (e) {
        Alert.alert('Não foi possível salvar', (e as Error).message);
      }
    };
    const askName = () => {
      const fallback = destination.label.split(',')[0].slice(0, 60);
      if (Platform.OS === 'ios') {
        Alert.prompt('Nome do favorito', undefined, (text) => save('other', text?.trim() || fallback), 'plain-text', fallback);
      } else {
        save('other', fallback);
      }
    };
    Alert.alert('Salvar destino', destination.label, [
      { text: 'Casa', onPress: () => save('home') },
      { text: 'Trabalho', onPress: () => save('work') },
      { text: 'Outro favorito', onPress: askName },
      { text: 'Cancelar', style: 'cancel' },
    ]);
  }

  function centerOnUser() {
    if (!position) return;
    mapRef.current?.animateToRegion({ ...position, latitudeDelta: 0.01, longitudeDelta: 0.01 }, 500);
  }

  const destAvailability = regionAvailability(trip ? trip.region_id : destRegionId);
  const distanceToDest =
    trip && position
      ? distanceMeters(position, { latitude: trip.destination_latitude, longitude: trip.destination_longitude })
      : null;
  const idle = !destination && !trip;

  return (
    <View style={styles.container}>
      <MapView
        ref={mapRef}
        style={StyleSheet.absoluteFill}
        initialRegion={{ ...DEFAULT_CENTER, latitudeDelta: 0.05, longitudeDelta: 0.05 }}
        mapType={Platform.OS === 'android' ? 'none' : 'standard'}
        showsUserLocation={locationStatus === 'granted'}
        showsMyLocationButton={false}
        toolbarEnabled={false}
        rotateEnabled={false}
        pitchEnabled={false}
        onLongPress={onLongPress}
        onPress={() => {
          setRegionInfo(null);
          setSelectedReportId(null);
        }}>
        {/* Base cartográfica do OpenStreetMap (substitui o mapa do Google/Apple). */}
        <UrlTile
          urlTemplate="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          maximumZ={19}
          shouldReplaceMapContent
          zIndex={-1}
        />

        {regions.map((r) => {
          const info = regionAvailability(r.properties.id);
          const level = info?.level ?? 'insufficient';
          return polygonsFromGeometry(r.geometry).map((p, i) => (
            <Polygon
              key={`r${r.properties.id}-${i}-${level}`}
              coordinates={p.outer}
              holes={p.holes}
              fillColor={levels[level].fill}
              strokeColor={levels[level].color}
              strokeWidth={1.5}
              tappable
              onPress={() => {
                if (!idle || !info) return;
                haptics.select();
                setSelectedReportId(null);
                setRegionInfo(info);
              }}
            />
          ));
        })}

        {lots.map((lot) => (
          <Marker
            key={`lot-${lot.id}`}
            coordinate={{ latitude: lot.latitude, longitude: lot.longitude }}
            title={lotName(lot)}
            description={lotFeeText(lot)}
            anchor={{ x: 0.5, y: 0.5 }}>
            <LotBadge lot={lot} size={24} />
          </Marker>
        ))}

        {reports.map((rep) => (
          <Marker
            key={`rep-${rep.id}`}
            coordinate={{ latitude: rep.latitude, longitude: rep.longitude }}
            title={reportKinds[rep.kind].label}
            description={rep.note ?? undefined}
            anchor={{ x: 0.5, y: 0.5 }}
            onPress={() => {
              if (!idle) return; // durante a viagem, só o balão com o título
              haptics.select();
              setRegionInfo(null);
              setSelectedReportId(rep.id);
            }}>
            <View style={styles.reportPin}>
              <Icon name={reportKinds[rep.kind].icon} size={16} color={colors.warningText} />
            </View>
          </Marker>
        ))}

        {destination && <Marker coordinate={destination} title={destination.label} pinColor={colors.primary} />}
      </MapView>

      {/* Topo: busca, legenda e avisos */}
      <View style={[styles.top, { paddingTop: insets.top + space.sm }]} pointerEvents="box-none">
        {!trip && <SearchBar cityId={city?.id} onSelect={chooseDestination} />}
        <View style={styles.legend} pointerEvents="none" accessible accessibilityLabel="Legenda: verde alta chance, laranja média, vermelho baixa, cinza sem dados">
          {LEGEND.map((lv) => (
            <View key={lv} style={styles.legendItem}>
              <View style={[styles.legendSwatch, { backgroundColor: levels[lv].color }]} />
              <Text style={styles.legendText} maxFontSizeMultiplier={FONT_SCALE_MAX}>
                {levels[lv].short}
              </Text>
            </View>
          ))}
        </View>
        {loadingCity && (
          <View style={styles.loadingPill} accessibilityRole="progressbar" accessibilityLabel="Carregando o mapa">
            <ActivityIndicator size="small" color={colors.primary} />
            <Text style={styles.loadingText} maxFontSizeMultiplier={FONT_SCALE_MAX}>
              Carregando regiões…
            </Text>
          </View>
        )}
        {error && <Banner message={error} actionLabel="Tentar de novo" onAction={refresh} />}
        {noLocation && (
          <Banner
            tone="warning"
            icon="location"
            message={
              locationStatus === 'denied'
                ? 'Sem acesso à localização: o app não detecta a chegada nem permite reportar.'
                : 'Os Serviços de Localização estão desligados.'
            }
            actionLabel="Abrir Ajustes"
            onAction={() => Linking.openSettings()}
          />
        )}
      </View>

      {/* Atribuição exigida pela licença do OpenStreetMap */}
      <Text style={styles.attribution} maxFontSizeMultiplier={1}>
        © OpenStreetMap
      </Text>

      {/* Botões flutuantes */}
      {idle && !regionInfo && !selectedReport && (
        <View style={styles.fabs}>
          {position && <IconButton icon="locate" label="Centralizar no meu local" onPress={centerOnUser} />}
          <IconButton
            icon="warning"
            label="Reportar algo aqui"
            color={colors.warning}
            onPress={() => {
              haptics.tap();
              setReporting(true);
            }}
          />
          <Pressable
            style={({ pressed }) => [styles.fab, pressed && styles.fabPressed]}
            accessibilityRole="button"
            accessibilityLabel="Vagas aqui agora? Informar se há vaga onde você está"
            onPress={() => setFeedbackMode('spontaneous')}>
            <Icon name="car" size={20} color={colors.textOnPrimary} />
            <Text style={styles.fabText} maxFontSizeMultiplier={FONT_SCALE_MAX}>
              Vagas aqui agora?
            </Text>
          </Pressable>
        </View>
      )}

      {/* Região tocada no mapa */}
      {regionInfo && idle && !selectedReport && (
        <BottomSheet>
          <View style={styles.sheetHeader}>
            <Text style={[type.overline, styles.flex]}>Região</Text>
            <IconButton icon="close" label="Fechar" size={32} floating={false} color={colors.textMuted} onPress={() => setRegionInfo(null)} />
          </View>
          <ChancePanel availability={regionInfo} context={chanceContext} gaugeSize={84} />
        </BottomSheet>
      )}

      {/* Reporte tocado no mapa */}
      {selectedReport && idle && (
        <BottomSheet>
          <ReportCard
            report={selectedReport}
            onChanged={(updated) => {
              updateReport(selectedReport.id, updated);
              if (!updated) setSelectedReportId(null);
              refresh();
            }}
            onClose={() => setSelectedReportId(null)}
          />
        </BottomSheet>
      )}

      {/* Prévia do destino */}
      {destination && !trip && (
        <BottomSheet footer={<Button title="Ir para lá" icon="navigate" onPress={startTrip} loading={starting} />}>
          <View style={styles.sheetHeader}>
            <View style={styles.flex}>
              <Text style={type.overline}>Destino</Text>
              <Text style={styles.sheetTitle} numberOfLines={2}>
                {destination.label}
              </Text>
            </View>
            <IconButton icon="star-outline" label="Salvar como favorito" size={36} floating={false} color={colors.warning} onPress={saveFavorite} />
            <IconButton icon="close" label="Fechar destino" size={36} floating={false} color={colors.textMuted} onPress={clearDestination} />
          </View>
          {destRegionId === undefined ? (
            <ActivityIndicator color={colors.primary} style={styles.spinner} accessibilityLabel="Calculando a chance" />
          ) : (
            <ChancePanel availability={destAvailability} context={chanceContext} />
          )}
          <NearbyLots lots={nearby} />
        </BottomSheet>
      )}

      {/* Viagem em andamento */}
      {trip && (
        <BottomSheet
          footer={
            <View style={styles.actions}>
              <Button title="Cancelar" variant="secondary" onPress={confirmCancel} style={styles.flex} />
              <Button
                title={trip.status === 'arrived' ? 'Responder' : 'Cheguei'}
                icon={trip.status === 'arrived' ? 'chatbubble-ellipses' : 'flag'}
                onPress={trip.status === 'arrived' ? () => setFeedbackMode('trip') : markArrived}
                style={styles.flex2}
              />
            </View>
          }>
          <View style={styles.sheetHeader}>
            <View style={styles.flex}>
              <Text style={type.overline}>
                {trip.status === 'arrived' ? 'Você chegou' : 'A caminho'}
                {distanceToDest !== null && trip.status === 'active' ? ` · faltam ${formatDistance(distanceToDest)}` : ''}
              </Text>
              <Text style={styles.sheetTitle} numberOfLines={2}>
                {trip.destination_label ?? trip.region_name ?? 'Destino'}
              </Text>
            </View>
          </View>
          <ChancePanel availability={destAvailability} context={chanceContext} gaugeSize={96} />
          <NearbyLots lots={nearby} />
        </BottomSheet>
      )}

      <FeedbackModal
        visible={feedbackMode !== null}
        mode={feedbackMode ?? 'trip'}
        subtitle={
          feedbackMode === 'trip'
            ? `Perto de ${trip?.destination_label ?? 'seu destino'}. Sua resposta atualiza a chance para todos.`
            : 'Responda sobre o lugar onde você está agora.'
        }
        onAnswer={answer}
        onClose={closeFeedback}
      />
      <ReportModal visible={reporting} onSubmit={submitReport} onClose={() => setReporting(false)} />
    </View>
  );
}

function NearbyLots({ lots }: { lots: ParkingLot[] }) {
  if (lots.length === 0) return null;
  return (
    <View>
      <Text style={styles.sectionTitle}>Estacionamentos por perto</Text>
      {lots.slice(0, 5).map((lot) => (
        <ParkingLotRow key={lot.id} lot={lot} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  // overflow hidden: nada do mapa (cartões em animação) desenha por cima da barra de abas.
  container: { flex: 1, backgroundColor: colors.background, overflow: 'hidden' },
  flex: { flex: 1 },
  flex2: { flex: 2 },
  top: { position: 'absolute', left: space.lg, right: space.lg, top: 0, gap: space.sm },
  legend: {
    flexDirection: 'row',
    alignSelf: 'flex-start',
    gap: space.md,
    backgroundColor: 'rgba(255,255,255,0.94)',
    borderRadius: radius.pill,
    paddingHorizontal: space.md,
    paddingVertical: space.xs + 2,
    ...shadow.sm,
  },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: space.xs },
  legendSwatch: { width: 10, height: 10, borderRadius: 5 },
  legendText: { fontSize: 11, color: colors.text, fontWeight: '600' },
  loadingPill: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    gap: space.sm,
    backgroundColor: colors.card,
    borderRadius: radius.pill,
    paddingHorizontal: space.md,
    paddingVertical: space.xs + 2,
    ...shadow.sm,
  },
  loadingText: { ...type.small, color: colors.text },
  attribution: {
    position: 'absolute',
    left: space.sm,
    bottom: space.xs + 2,
    fontSize: 10,
    color: colors.textMuted,
    backgroundColor: 'rgba(255,255,255,0.8)',
    paddingHorizontal: space.xs,
  },
  fabs: { position: 'absolute', right: space.lg, bottom: space.xxl, alignItems: 'flex-end', gap: space.md },
  fab: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    backgroundColor: colors.primary,
    borderRadius: radius.pill,
    paddingHorizontal: space.xl,
    paddingVertical: 14,
    ...shadow.md,
  },
  fabPressed: { opacity: 0.9, transform: [{ scale: 0.97 }] },
  fabText: { color: colors.textOnPrimary, fontWeight: '700', fontSize: 15 },
  reportPin: {
    width: 30,
    height: 30,
    borderRadius: 15,
    backgroundColor: colors.warningSoft,
    borderWidth: 2,
    borderColor: colors.warning,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sheetHeader: { flexDirection: 'row', alignItems: 'center', gap: space.xs },
  sheetTitle: { ...type.heading, marginTop: 2 },
  spinner: { marginVertical: space.xxl },
  sectionTitle: { ...type.caption, fontWeight: '700', marginBottom: 2 },
  actions: { flexDirection: 'row', gap: space.md - 2 },
});
