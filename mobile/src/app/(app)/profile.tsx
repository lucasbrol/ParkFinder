/** Perfil: progresso (incentivos), conquistas, viagens, lugares salvos e privacidade (LGPD). */
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Alert, Pressable, RefreshControl, ScrollView, Share, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { DeleteAccountModal } from '@/components/delete-account-modal';
import { Button, Card } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { colors, levels, PLACE_ICON, radius, sourceText } from '@/lib/theme';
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
  const [exporting, setExporting] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [p, t, pl] = await Promise.all([api.progress(), api.myTrips(), api.places()]);
      setProgress(p);
      setTrips(t);
      setPlaces(pl);
    } catch (e) {
      Alert.alert('Erro ao carregar', (e as Error).message);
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

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={<RefreshControl refreshing={loading} onRefresh={load} />}>
        <Text style={styles.hello}>Olá, {user?.name.split(' ')[0]}</Text>

        {progress && (
          <>
            <Card style={styles.levelCard}>
              <Text style={styles.levelName}>{progress.level}</Text>
              <Text style={styles.points}>{progress.points} pontos</Text>
              <View style={styles.bar}>
                <View style={[styles.barFill, { width: `${Math.round(Math.min(1, toNext) * 100)}%` }]} />
              </View>
              <Text style={styles.mutedLight}>
                {progress.next_level
                  ? `Faltam ${progress.next_level_points! - progress.points} pontos para ${progress.next_level}`
                  : 'Nível máximo alcançado!'}
              </Text>
            </Card>

            <View style={styles.stats}>
              <Stat value={progress.helped_drivers} label="motoristas ajudados" />
              <Stat value={progress.streak_days} label={progress.streak_days === 1 ? 'dia seguido' : 'dias seguidos'} />
              <Stat value={progress.contributions} label="contribuições" />
            </View>

            <Text style={styles.section}>Conquistas</Text>
            <View style={styles.badges}>
              {progress.badges.map((b) => (
                <View key={b.code} style={[styles.badge, b.achieved && styles.badgeDone]}>
                  <Text style={styles.badgeIcon}>{b.achieved ? '🏅' : '🔒'}</Text>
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

        <Text style={styles.section}>Minhas viagens</Text>
        {trips.length === 0 ? (
          <Text style={styles.muted}>Nenhuma viagem ainda. Escolha um destino no mapa.</Text>
        ) : (
          trips.map((t) => (
            <Card key={t.id} style={styles.trip}>
              <View style={{ flex: 1 }}>
                <Text style={styles.tripTitle} numberOfLines={1}>
                  {t.destination_label ?? t.region_name ?? 'Destino'}
                </Text>
                <Text style={styles.muted}>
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
              {t.found_spot != null && <Text style={styles.tripResult}>{t.found_spot ? '✅' : '❌'}</Text>}
            </Card>
          ))
        )}

        <Text style={styles.section}>Lugares salvos</Text>
        {places.length === 0 ? (
          <Text style={styles.muted}>Salve Casa, Trabalho e outros lugares pelo botão ☆ ao escolher um destino.</Text>
        ) : (
          places.map((p) => (
            <Card key={p.id} style={styles.trip}>
              <Text style={styles.placeIcon}>{PLACE_ICON[p.kind]}</Text>
              <View style={{ flex: 1 }}>
                <Text style={styles.tripTitle}>{p.name}</Text>
                {p.label && (
                  <Text style={styles.muted} numberOfLines={1}>
                    {p.label}
                  </Text>
                )}
              </View>
              <Pressable hitSlop={10} onPress={() => removePlace(p)} accessibilityLabel={`Remover ${p.name}`}>
                <Text style={styles.remove}>✕</Text>
              </Pressable>
            </Card>
          ))
        )}

        <Text style={styles.section}>Privacidade e dados</Text>
        <Card style={styles.privacy}>
          <Text style={styles.muted}>
            Suas posições exatas ficam ligadas à conta por até {policy?.retention_days ?? 90} dias; depois são
            arredondadas e anonimizadas (LGPD).
          </Text>
          <Button title="Ver Política de Privacidade" variant="secondary" onPress={() => router.push('/privacy')} />
          <Button title="Baixar meus dados" variant="secondary" onPress={exportData} loading={exporting} />
          <Button title="Limpar histórico de destinos" variant="secondary" onPress={confirmClearHistory} />
          <Button title="Excluir minha conta" variant="ghost" onPress={() => setDeleting(true)} />
        </Card>

        <Button title="Sair" variant="secondary" onPress={signOut} style={{ marginTop: 16 }} />
      </ScrollView>
      <DeleteAccountModal visible={deleting} onConfirm={deleteAccount} onClose={() => setDeleting(false)} />
    </SafeAreaView>
  );
}

function Stat({ value, label }: { value: number; label: string }) {
  return (
    <Card style={styles.stat}>
      <Text style={styles.statValue}>{value}</Text>
      <Text style={styles.statLabel}>{label}</Text>
    </Card>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  container: { padding: 16, gap: 12, paddingBottom: 40 },
  hello: { fontSize: 26, fontWeight: '800', color: colors.text },
  levelCard: { gap: 6, backgroundColor: colors.primaryDark, borderColor: colors.primaryDark },
  levelName: { fontSize: 14, color: '#BFDBFE', fontWeight: '700', textTransform: 'uppercase' },
  points: { fontSize: 32, color: '#fff', fontWeight: '800' },
  bar: { height: 10, borderRadius: 5, backgroundColor: 'rgba(255,255,255,0.25)', overflow: 'hidden' },
  barFill: { height: 10, borderRadius: 5, backgroundColor: '#FBBF24' },
  muted: { fontSize: 13, color: colors.textMuted },
  mutedLight: { fontSize: 13, color: '#BFDBFE' },
  stats: { flexDirection: 'row', gap: 10 },
  stat: { flex: 1, alignItems: 'center', padding: 12 },
  statValue: { fontSize: 24, fontWeight: '800', color: colors.text },
  statLabel: { fontSize: 11, color: colors.textMuted, textAlign: 'center' },
  section: { fontSize: 18, fontWeight: '800', color: colors.text, marginTop: 8 },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  badge: {
    width: '48%',
    padding: 12,
    borderRadius: radius.md,
    backgroundColor: '#F1F5F9',
    gap: 4,
    opacity: 0.75,
  },
  badgeDone: { backgroundColor: '#FEF3C7', opacity: 1 },
  badgeIcon: { fontSize: 24 },
  badgeTitle: { fontSize: 14, fontWeight: '700', color: colors.text },
  badgeDesc: { fontSize: 12, color: colors.textMuted },
  badgeProgress: { fontSize: 12, fontWeight: '700', color: colors.primary },
  trip: { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 12 },
  tripTitle: { fontSize: 15, fontWeight: '700', color: colors.text },
  tripChance: { fontSize: 12, fontWeight: '700', marginTop: 2 },
  tripResult: { fontSize: 22 },
  placeIcon: { fontSize: 22 },
  remove: { fontSize: 16, color: colors.textMuted, padding: 4 },
  privacy: { gap: 10 },
});
