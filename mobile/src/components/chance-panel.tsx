/** Bloco "chance de estacionar" usado na prévia do destino e durante a viagem. */
import { StyleSheet, Text, View } from 'react-native';

import { ChanceGauge } from '@/components/chance-gauge';
import { colors, levels } from '@/lib/theme';
import type { AvailabilityProperties } from '@/lib/types';

export function ChancePanel({
  availability,
  windowMinutes,
  gaugeSize = 112,
}: {
  availability: AvailabilityProperties | null;
  windowMinutes: number;
  gaugeSize?: number;
}) {
  const level = availability?.level ?? null;
  const info = level ? levels[level] : null;

  let detail: string;
  if (!availability) {
    detail = 'Este destino ainda não faz parte das regiões monitoradas.';
  } else if (availability.level === 'insufficient') {
    const n = availability.total;
    detail =
      n === 0
        ? `Ninguém informou nada aqui na última ${windowMinutes === 60 ? 'hora' : `${windowMinutes} min`}. Seja o primeiro!`
        : `Só ${n} ${n === 1 ? 'motorista informou' : 'motoristas informaram'} recentemente; precisamos de pelo menos 5.`;
  } else {
    detail = `Baseado em ${availability.total} motoristas na última ${windowMinutes === 60 ? 'hora' : `${windowMinutes} min`}: ${availability.found_count} encontraram vaga.`;
  }

  return (
    <View style={styles.row}>
      <ChanceGauge level={level} index={availability?.availability_index ?? null} size={gaugeSize} />
      <View style={styles.text}>
        {availability && <Text style={styles.region}>{availability.region_name}</Text>}
        <Text style={[styles.level, { color: info?.color ?? colors.textMuted }]}>{info?.label ?? 'Sem informação'}</Text>
        <Text style={styles.detail}>{detail}</Text>
        <View style={styles.live}>
          <View style={styles.dot} />
          <Text style={styles.liveText}>Atualiza em tempo real</Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 16 },
  text: { flex: 1, gap: 4 },
  region: { fontSize: 13, color: colors.textMuted, fontWeight: '600', textTransform: 'uppercase' },
  level: { fontSize: 19, fontWeight: '800' },
  detail: { fontSize: 13, color: colors.textMuted, lineHeight: 18 },
  live: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 2 },
  dot: { width: 8, height: 8, borderRadius: 4, backgroundColor: colors.success },
  liveText: { fontSize: 11, color: colors.textMuted },
});
