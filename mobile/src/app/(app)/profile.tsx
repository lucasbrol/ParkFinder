/** Perfil: progresso (incentivos), conquistas, viagens, lugares salvos e privacidade (LGPD). */
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Alert, RefreshControl, ScrollView, Share, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { DeleteAccountModal } from '@/components/delete-account-modal';
import { Icon } from '@/components/icon';
import { Banner, Button, Card, EmptyState, IconButton, SectionTitle, Skeleton } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { colors, levels, placeIcon, radius, sourceText, space, type } from '@/lib/theme';
import type { Progress, SavedPlace, Trip } from '@/lib/types';

const STATUS: Record<Trip['status'], string> = {
  active: 'A caminho',
  arrived: 'Aguardando resposta',
  completed: 'Concluída',
  cancelled: 'Cancelada',
};

function formatDate(iso: string) {
  const d = new Date(iso);
  return `${d.toLocaleDateString('pt-BR')} ${d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}`;
}

export default function ProfileScreen() {
  const { user, policy, signOut, deleteAccount } = useAuth();
  const [progress, setProgress] = useState<Progress | null>(null);
  const [trips, setTrips] = useState<Trip[]>([]);
  const [places, setPlaces] = useState<SavedPlace[]>([]);
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [p, t, pl] = await Promise.all([api.progress(), api.myTrips(), api.places()]);
      setProgress(p);
      setTrips(t);
      setPlaces(pl);
      setError(null);
      setLoaded(true);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load]),
  );

  function removePlace(place: SavedPlace) {
    Alert.alert(`Remover "${place.name}"?`, place.label ?? undefined, [
      { text: 'Voltar', style: 'cancel' },
      {
        text: 'Remover',
        style: 'destructive',
        onPress: async () => {
          try {
            await api.deletePlace(place.id);
            setPlaces((cur) => cur.filter((p) => p.id !== place.id));
          } catch (e) {
            Alert.alert('Não foi possível remover', (e as Error).message);
          }
        },
      },
    ]);
  }

  async function exportData() {
    setExporting(true);
    try {
      const data = await api.exportData();
      // Compartilha o JSON (salvar em Arquivos, enviar por e-mail...): direito de acesso e portabilidade.
      await Share.share({ title: 'Meus dados do ParkFinder', message: JSON.stringify(data, null, 2) });
    } catch (e) {
      Alert.alert('Não foi possível exportar', (e as Error).message);
    } finally {
      setExporting(false);
    }
  }

  function confirmClearHistory() {
    Alert.alert(
      'Limpar histórico de destinos?',
      'Suas viagens deixam de aparecer aqui e nos destinos recentes. As respostas continuam contando, de forma anônima.',
      [
        { text: 'Voltar', style: 'cancel' },
        {
          text: 'Limpar',
          style: 'destructive',
          onPress: async () => {
            try {
              await api.clearHistory();
              await load();
            } catch (e) {
              Alert.alert('Não foi possível limpar', (e as Error).message);
            }
          },
        },
      ],
    );
  }

  const toNext =
    progress?.next_level_points != null
      ? (progress.points - progress.level_floor) / (progress.next_level_points - progress.level_floor)
      : 1;
  const firstLoad = !loaded && !error;

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={<RefreshControl refreshing={loading && loaded} onRefresh={load} />}>
        <Text style={type.display} accessibilityRole="header">
          Olá, {user?.name.split(' ')[0]}
        </Text>

        {error && <Banner message={error} actionLabel="Tentar de novo" onAction={load} />}

        {firstLoad && <ProfileSkeleton />}

        {progress && (
          <>
            <Card style={styles.levelCard}>
              <View style={styles.levelRow}>
                <Icon name="ribbon" size={18} color={colors.primarySoft} />
                <Text style={styles.levelName}>{progress.level}</Text>
              </View>
              <Text style={styles.points}>{progress.points} pontos</Text>
              <View
                style={styles.bar}
                accessibilityRole="progressbar"
                accessibilityValue={{ min: 0, max: 100, now: Math.round(Math.min(1, toNext) * 100) }}>
                <View style={[styles.barFill, { width: `${Math.round(Math.min(1, toNext) * 100)}%` }]} />
              </View>
              <Text style={styles.mutedLight}>
                {progress.next_level
                  ? `Faltam ${progress.next_level_points! - progress.points} pontos para ${progress.next_level}`
                  : 'Nível máximo alcançado!'}
              </Text>
            </Card>

            <View style={styles.stats}>
              <Stat icon="people" value={progress.helped_drivers} label="motoristas ajudados" />
              <Stat
                icon="flame"
                value={progress.streak_days}
                label={progress.streak_days === 1 ? 'dia seguido' : 'dias seguidos'}
              />
              <Stat icon="chatbubbles" value={progress.contributions} label="contribuições" />
            </View>

            <SectionTitle icon="trophy">Conquistas</SectionTitle>
            <View style={styles.badges}>
              {progress.badges.map((b) => (
                <View
                  key={b.code}
                  style={[styles.badge, b.achieved && styles.badgeDone]}
                  accessible
                  accessibilityLabel={`${b.title}: ${b.description}. ${b.achieved ? 'Conquistada' : `${b.current} de ${b.target}`}`}>
                  <Icon
                    name={b.achieved ? 'medal' : 'lock-closed'}
                    size={24}
                    color={b.achieved ? colors.warning : colors.textMuted}
                  />
                  <Text style={styles.badgeTitle}>{b.title}</Text>
                  <Text style={styles.badgeDesc}>{b.description}</Text>
                  {!b.achieved && (
                    <Text style={styles.badgeProgress}>
                      {b.current}/{b.target}
                    </Text>
                  )}
                </View>
              ))}
            </View>
          </>
        )}

        {loaded && (
          <>
            <SectionTitle icon="car">Minhas viagens</SectionTitle>
            {trips.length === 0 ? (
              <EmptyState
                icon="map-outline"
                title="Nenhuma viagem ainda"
                message="Escolha um destino no mapa para ver a chance de estacionar."
              />
            ) : (
              trips.map((t) => (
                <Card key={t.id} style={styles.row}>
                  <View style={styles.flex}>
                    <Text style={styles.rowTitle} numberOfLines={1}>
                      {t.destination_label ?? t.region_name ?? 'Destino'}
                    </Text>
                    <Text style={type.caption}>
                      {formatDate(t.started_at)} · {STATUS[t.status]}
                    </Text>
                    {t.shown_level && (
                      <Text style={[styles.tripChance, { color: levels[t.shown_level].color }]}>
                        Chance mostrada:{' '}
                        {t.shown_index != null && t.shown_level !== 'insufficient'
                          ? `${Math.round(t.shown_index * 100)}%`
                          : levels[t.shown_level].short}
                        {t.shown_source && t.shown_source !== 'none' ? ` · ${sourceText[t.shown_source]}` : ''}
                      </Text>
                    )}
                  </View>
                  {t.found_spot != null && (
                    <Icon
                      name={t.found_spot ? 'checkmark-circle' : 'close-circle'}
                      size={26}
                      color={t.found_spot ? colors.success : colors.danger}
                    />
                  )}
                </Card>
              ))
            )}

            <SectionTitle icon="star">Lugares salvos</SectionTitle>
            {places.length === 0 ? (
              <EmptyState
                icon="star-outline"
                title="Nenhum lugar salvo"
                message="Ao escolher um destino, toque na estrela para salvar Casa, Trabalho ou outro favorito."
              />
            ) : (
              places.map((p) => (
                <Card key={p.id} style={styles.row}>
                  <View style={styles.placeIcon}>
                    <Icon name={placeIcon[p.kind]} size={18} color={colors.primary} />
                  </View>
                  <View style={styles.flex}>
                    <Text style={styles.rowTitle}>{p.name}</Text>
                    {p.label && (
                      <Text style={type.caption} numberOfLines={1}>
                        {p.label}
                      </Text>
                    )}
                  </View>
                  <IconButton
                    icon="trash-outline"
                    label={`Remover ${p.name}`}
                    size={36}
                    floating={false}
                    color={colors.textMuted}
                    onPress={() => removePlace(p)}
                  />
                </Card>
              ))
            )}
          </>
        )}

        <SectionTitle icon="shield-checkmark">Privacidade e dados</SectionTitle>
        <Card style={styles.privacy}>
          <Text style={type.caption}>
            Suas posições exatas ficam ligadas à conta por até {policy?.retention_days ?? 90} dias; depois são
            arredondadas e anonimizadas (LGPD).
          </Text>
          <Button
            title="Ver Política de Privacidade"
            icon="document-text-outline"
            variant="secondary"
            onPress={() => router.push('/privacy')}
          />
          <Button
            title="Baixar meus dados"
            icon="download-outline"
            variant="secondary"
            onPress={exportData}
            loading={exporting}
          />
          <Button
            title="Limpar histórico de destinos"
            icon="time-outline"
            variant="secondary"
            onPress={confirmClearHistory}
          />
          <Button title="Excluir minha conta" icon="trash-outline" variant="ghost" onPress={() => setDeleting(true)} />
        </Card>

        <Button title="Sair" icon="log-out-outline" variant="secondary" onPress={signOut} style={styles.signOut} />
      </ScrollView>
      <DeleteAccountModal visible={deleting} onConfirm={deleteAccount} onClose={() => setDeleting(false)} />
    </SafeAreaView>
  );
}

function Stat({ icon, value, label }: { icon: 'people' | 'flame' | 'chatbubbles'; value: number; label: string }) {
  return (
    <Card style={styles.stat}>
      <Icon name={icon} size={18} color={colors.primary} />
      <Text style={styles.statValue}>{value}</Text>
      <Text style={styles.statLabel}>{label}</Text>
    </Card>
  );
}

function ProfileSkeleton() {
  return (
    <View style={styles.skeleton} accessibilityRole="progressbar" accessibilityLabel="Carregando o perfil">
      <Skeleton height={132} style={styles.skeletonCard} />
      <View style={styles.stats}>
        <Skeleton height={84} width="31%" style={styles.statSkeleton} />
        <Skeleton height={84} width="31%" style={styles.statSkeleton} />
        <Skeleton height={84} width="31%" style={styles.statSkeleton} />
      </View>
      <Skeleton height={20} width="40%" />
      <Skeleton height={64} />
      <Skeleton height={64} />
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  container: { padding: space.lg, gap: space.md, paddingBottom: space.xxl * 2 },
  flex: { flex: 1 },
  levelCard: { gap: space.xs + 2, backgroundColor: colors.primaryDark, borderColor: colors.primaryDark },
  levelRow: { flexDirection: 'row', alignItems: 'center', gap: space.xs + 2 },
  levelName: { ...type.overline, fontSize: 14, color: colors.primarySoft },
  points: { fontSize: 32, color: colors.textOnPrimary, fontWeight: '800' },
  bar: { height: 10, borderRadius: 5, backgroundColor: 'rgba(255,255,255,0.25)', overflow: 'hidden' },
  barFill: { height: 10, borderRadius: 5, backgroundColor: '#FBBF24' },
  mutedLight: { fontSize: 13, color: colors.primarySoft },
  stats: { flexDirection: 'row', gap: space.md - 2 },
  stat: { flex: 1, alignItems: 'center', padding: space.md, gap: 2 },
  statValue: { fontSize: 24, fontWeight: '800', color: colors.text },
  statLabel: { fontSize: 11, color: colors.textMuted, textAlign: 'center' },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: space.md - 2 },
  badge: {
    width: '48%',
    padding: space.md,
    borderRadius: radius.md,
    backgroundColor: '#F1F5F9',
    gap: space.xs,
    opacity: 0.8,
  },
  badgeDone: { backgroundColor: '#FEF3C7', opacity: 1 },
  badgeTitle: { fontSize: 14, fontWeight: '700', color: colors.text },
  badgeDesc: { fontSize: 12, color: colors.textMuted },
  badgeProgress: { fontSize: 12, fontWeight: '700', color: colors.primary },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.md, padding: space.md },
  rowTitle: { fontSize: 15, fontWeight: '700', color: colors.text },
  tripChance: { fontSize: 12, fontWeight: '700', marginTop: 2 },
  placeIcon: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.primarySoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  privacy: { gap: space.md - 2 },
  signOut: { marginTop: space.lg },
  skeleton: { gap: space.md },
  skeletonCard: { borderRadius: radius.lg },
  statSkeleton: { borderRadius: radius.lg },
});
