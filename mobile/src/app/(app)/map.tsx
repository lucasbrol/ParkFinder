/**
 * Tela principal: "Para onde você vai?"
 *
 * 1. Mapa com as regiões coloridas pela disponibilidade e todos os estacionamentos.
 * 2. O motorista escolhe o destino (busca ou toque longo no mapa) e vê a chance de estacionar.
 * 3. "Ir para lá" inicia a viagem; perto do destino (ou em "Cheguei") o app pergunta se conseguiu.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Alert, Platform, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import MapView, { Marker, Polygon, UrlTile, type LongPressEvent } from 'react-native-maps';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ChancePanel } from '@/components/chance-panel';
import { FeedbackModal, type FeedbackMode } from '@/components/feedback-modal';
import { LotBadge, lotFeeText, lotName, ParkingLotRow } from '@/components/parking-lot-row';
import { ReportCard } from '@/components/report-card';
import { ReportModal } from '@/components/report-modal';
import { SearchBar } from '@/components/search-bar';
import { Button } from '@/components/ui';
import { useCityData } from '@/hooks/use-city-data';
import { useUserLocation } from '@/hooks/use-user-location';
import { api } from '@/lib/api';
import { distanceMeters, formatDistance, polygonsFromGeometry } from '@/lib/geo';
import { cancelReminder, onReminderTapped, scheduleFeedbackReminder } from '@/lib/notifications';
import { colors, levels, radius, reportKinds, shadow } from '@/lib/theme';
import type { AvailabilityProperties, Destination, ParkingLot, PlaceKind, ReportKind, Trip } from '@/lib/types';

/** Distância para considerar que o motorista chegou ao destino. */
const ARRIVAL_RADIUS_M = 150;
/** Centro inicial (Ouro Branco-MG) até a cidade carregar da API. */
const DEFAULT_CENTER = { latitude: -20.5208, longitude: -43.6928 };

export default function MapScreen() {
  const insets = useSafeAreaInsets();
  const mapRef = useRef<MapView>(null);
  const { city, regions, availability, reports, lots, error, refresh, regionAvailability, updateReport } =
    useCityData();
  const { position, denied } = useUserLocation();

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
    setDestination(d);
    mapRef.current?.animateToRegion({ ...d, latitudeDelta: 0.012, longitudeDelta: 0.012 }, 500);
    await loadDestinationDetails(d);
  }

  async function onLongPress(e: LongPressEvent) {
    if (trip) return;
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
      Alert.alert(
        rep.merged ? 'Já tinham avisado' : 'Obrigado pelo aviso!',
        rep.merged
          ? 'Alguém já reportou isso aqui perto. Contamos o seu como confirmação.'
          : 'Outros motoristas vão ver o aviso no mapa.',
      );
      refresh();
    } catch (e) {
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
      { text: '🏠 Casa', onPress: () => save('home') },
      { text: '💼 Trabalho', onPress: () => save('work') },
      { text: '⭐ Outro favorito', onPress: askName },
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

  return (
    <View style={styles.container}>
      <MapView
        ref={mapRef}
        style={StyleSheet.absoluteFill}
        initialRegion={{ ...DEFAULT_CENTER, latitudeDelta: 0.05, longitudeDelta: 0.05 }}
        mapType={Platform.OS === 'android' ? 'none' : 'standard'}
        showsUserLocation={!denied}
        showsMyLocationButton={false}
        toolbarEnabled={false}
        rotateEnabled={false}
        pitchEnabled={false}
        onLongPress={onLongPress}
        onPress={() => setRegionInfo(null)}>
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
              onPress={() => !trip && !destination && info && setRegionInfo(info)}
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
              if (trip || destination) return; // durante a viagem, só o balão com o título
              setRegionInfo(null);
              setSelectedReportId(rep.id);
            }}>
            <View style={styles.reportPin}>
              <Text style={styles.reportPinText}>{reportKinds[rep.kind].icon}</Text>
            </View>
          </Marker>
        ))}

        {destination && (
          <Marker coordinate={destination} title={destination.label} pinColor={colors.primary} />
        )}
      </MapView>

      {/* Topo: busca e legenda */}
      <View style={[styles.top, { paddingTop: insets.top + 8 }]} pointerEvents="box-none">
        {!trip && <SearchBar cityId={city?.id} onSelect={chooseDestination} />}
        <View style={styles.legend} pointerEvents="none">
          {(['high', 'medium', 'low', 'insufficient'] as const).map((lv) => (
            <View key={lv} style={styles.legendItem}>
              <View style={[styles.legendSwatch, { backgroundColor: levels[lv].color }]} />
              <Text style={styles.legendText}>{levels[lv].short}</Text>
            </View>
          ))}
        </View>
        {error && <Text style={styles.error}>{error}</Text>}
        {denied && <Text style={styles.error}>Localização desativada: a detecção de chegada não vai funcionar.</Text>}
      </View>

      {/* Atribuição exigida pela licença do OpenStreetMap */}
      <Text style={[styles.attribution, { bottom: 6 }]}>© OpenStreetMap</Text>

      {/* Botões flutuantes */}
      {!destination && !trip && (
        <View style={[styles.fabs, { bottom: 24 }]}>
          {position && (
            <Pressable style={styles.fabSmall} onPress={centerOnUser} accessibilityLabel="Centralizar em mim">
              <Text style={styles.fabSmallText}>◎</Text>
            </Pressable>
          )}
          <Pressable
            style={styles.fabSmall}
            onPress={() => setReporting(true)}
            accessibilityLabel="Reportar algo aqui">
            <Text style={styles.fabReport}>⚠️</Text>
          </Pressable>
          <Pressable style={styles.fab} onPress={() => setFeedbackMode('spontaneous')}>
            <Text style={styles.fabText}>Vagas aqui agora?</Text>
          </Pressable>
        </View>
      )}

      {/* Região tocada no mapa */}
      {regionInfo && !destination && !trip && !selectedReport && (
        <View style={[styles.sheet, styles.regionCard]}>
          <ChancePanel availability={regionInfo} context={chanceContext} gaugeSize={84} />
        </View>
      )}

      {/* Reporte tocado no mapa */}
      {selectedReport && !destination && !trip && (
        <View style={styles.sheet}>
          <ReportCard
            report={selectedReport}
            onChanged={(updated) => {
              updateReport(selectedReport.id, updated);
              if (!updated) setSelectedReportId(null);
              refresh();
            }}
            onClose={() => setSelectedReportId(null)}
          />
        </View>
      )}

      {/* Prévia do destino */}
      {destination && !trip && (
        <View style={styles.sheet}>
          <View style={styles.sheetHeader}>
            <View style={{ flex: 1 }}>
              <Text style={styles.sheetKicker}>Destino</Text>
              <Text style={styles.sheetTitle} numberOfLines={2}>
                {destination.label}
              </Text>
            </View>
            <Pressable hitSlop={12} onPress={saveFavorite} accessibilityLabel="Salvar como favorito">
              <Text style={styles.star}>☆</Text>
            </Pressable>
            <Pressable hitSlop={12} onPress={clearDestination} accessibilityLabel="Fechar">
              <Text style={styles.close}>✕</Text>
            </Pressable>
          </View>
          {destRegionId === undefined ? (
            <ActivityIndicator color={colors.primary} style={{ marginVertical: 24 }} />
          ) : (
            <ChancePanel availability={destAvailability} context={chanceContext} />
          )}
          <NearbyLots lots={nearby} />
          <Button title="Ir para lá" onPress={startTrip} loading={starting} />
        </View>
      )}

      {/* Viagem em andamento */}
      {trip && (
        <View style={styles.sheet}>
          <View style={styles.sheetHeader}>
            <View style={{ flex: 1 }}>
              <Text style={styles.sheetKicker}>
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
          <View style={styles.actions}>
            <Button title="Cancelar" variant="secondary" onPress={confirmCancel} style={{ flex: 1 }} />
            <Button
              title={trip.status === 'arrived' ? 'Responder' : 'Cheguei'}
              onPress={trip.status === 'arrived' ? () => setFeedbackMode('trip') : markArrived}
              style={{ flex: 2 }}
            />
          </View>
        </View>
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
      <ScrollView style={{ maxHeight: 132 }} nestedScrollEnabled>
        {lots.slice(0, 5).map((lot) => (
          <ParkingLotRow key={lot.id} lot={lot} />
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  top: { position: 'absolute', left: 16, right: 16, top: 0, gap: 8 },
  legend: {
    flexDirection: 'row',
    alignSelf: 'flex-start',
    gap: 10,
    backgroundColor: 'rgba(255,255,255,0.92)',
    borderRadius: radius.sm,
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  legendSwatch: { width: 10, height: 10, borderRadius: 3 },
  legendText: { fontSize: 11, color: colors.text, fontWeight: '600' },
  error: {
    backgroundColor: '#FEF2F2',
    color: colors.danger,
    padding: 10,
    borderRadius: radius.sm,
    fontSize: 13,
    overflow: 'hidden',
  },
  attribution: {
    position: 'absolute',
    left: 8,
    fontSize: 10,
    color: colors.textMuted,
    backgroundColor: 'rgba(255,255,255,0.8)',
    paddingHorizontal: 4,
  },
  fabs: { position: 'absolute', right: 16, alignItems: 'flex-end', gap: 12 },
  fab: { backgroundColor: colors.primary, borderRadius: 28, paddingHorizontal: 20, paddingVertical: 14, ...shadow },
  fabText: { color: '#fff', fontWeight: '700', fontSize: 15 },
  fabSmall: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#fff',
    alignItems: 'center',
    justifyContent: 'center',
    ...shadow,
  },
  fabSmallText: { fontSize: 24, color: colors.primary },
  fabReport: { fontSize: 22 },
  reportPin: {
    width: 30,
    height: 30,
    borderRadius: 15,
    backgroundColor: '#FFFBEB',
    borderWidth: 2,
    borderColor: colors.warning,
    alignItems: 'center',
    justifyContent: 'center',
  },
  reportPinText: { fontSize: 15 },
  star: { fontSize: 22, color: colors.warning, marginRight: 8 },
  sheet: {
    position: 'absolute',
    left: 12,
    right: 12,
    bottom: 12,
    backgroundColor: '#fff',
    borderRadius: radius.lg,
    padding: 18,
    gap: 14,
    ...shadow,
  },
  regionCard: { paddingVertical: 14 },
  sheetHeader: { flexDirection: 'row', alignItems: 'flex-start', gap: 12 },
  sheetKicker: { fontSize: 12, color: colors.textMuted, fontWeight: '700', textTransform: 'uppercase' },
  sheetTitle: { fontSize: 18, fontWeight: '700', color: colors.text },
  close: { fontSize: 18, color: colors.textMuted },
  sectionTitle: { fontSize: 13, fontWeight: '700', color: colors.textMuted, marginBottom: 2 },
  actions: { flexDirection: 'row', gap: 10 },
});
