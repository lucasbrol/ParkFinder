/**
 * Bloco "chance de estacionar" usado na prévia do destino e durante a viagem.
 * Diz de onde veio a estimativa (agora na região, agora no bairro ou pelo histórico),
 * com qual confiança, e mostra os reportes ativos na região.
 */
import { StyleSheet, Text, View } from 'react-native';

import { ChanceGauge } from '@/components/chance-gauge';
import { Icon } from '@/components/icon';
import { colors, levels, radius, reportKinds, space, type } from '@/lib/theme';
import type { AvailabilityProperties, ReportKind } from '@/lib/types';

const CONFIDENCE = { high: 'Confiança alta', medium: 'Confiança média', low: 'Confiança baixa', none: '' };

export interface ChanceContext {
  windowMinutes: number;
  /** Ex.: "dias úteis", "sábados", "domingos e feriados". */
  dayTypeLabel?: string | null;
  hour?: number | null;
}

function windowText(minutes: number) {
  return minutes === 60 ? 'na última hora' : `nos últimos ${minutes} min`;
}

function describe(a: AvailabilityProperties, ctx: ChanceContext): string {
  const people = (n: number) => `${n} ${n === 1 ? 'motorista' : 'motoristas'}`;
  switch (a.source) {
    case 'live_zone':
      return `Baseado em ${people(a.total)} ${windowText(ctx.windowMinutes)}: ${a.found_count} encontraram vaga.`;
    case 'live_area':
      return `Poucos dados nesta região, então estimamos pelo bairro, com quem informou ${windowText(ctx.windowMinutes)}.`;
    case 'history': {
      const when = ctx.dayTypeLabel && ctx.hour != null ? ` em ${ctx.dayTypeLabel}, por volta das ${ctx.hour}h` : '';
      return `Ninguém informou agora. Costuma ser assim${when} (${a.history_total} respostas nas últimas semanas).`;
    }
    default:
      return a.total === 0
        ? `Ninguém informou nada aqui ${windowText(ctx.windowMinutes)}. Seja o primeiro!`
        : `Só ${people(a.total)} ${a.total === 1 ? 'informou' : 'informaram'} recentemente; precisamos de mais respostas.`;
  }
}

export function ChancePanel({
  availability,
  context,
  gaugeSize = 112,
}: {
  availability: AvailabilityProperties | null;
  context: ChanceContext;
  gaugeSize?: number;
}) {
  const level = availability?.level ?? null;
  const info = level ? levels[level] : null;
  const detail = availability
    ? describe(availability, context)
    : 'Este destino ainda não faz parte das regiões monitoradas.';
  const alerts = Object.entries(availability?.alerts ?? {}) as [ReportKind, number][];
  const live = availability?.source === 'live_zone' || availability?.source === 'live_area';

  return (
    <View style={styles.wrapper}>
      <View style={styles.row}>
        <ChanceGauge level={level} index={availability?.availability_index ?? null} size={gaugeSize} />
        <View style={styles.text}>
          {availability && <Text style={styles.region}>{availability.region_name}</Text>}
          <Text style={[styles.level, { color: info?.color ?? colors.textMuted }]}>
            {info?.label ?? 'Sem informação'}
          </Text>
          <Text style={styles.detail}>{detail}</Text>
          {availability && availability.source !== 'none' && (
            <View style={styles.live}>
              <View style={[styles.dot, { backgroundColor: live ? colors.success : colors.warning }]} />
              <Text style={styles.liveText}>
                {live ? 'Atualiza em tempo real' : 'Estimativa pelo histórico'} · {CONFIDENCE[availability.confidence]}
              </Text>
            </View>
          )}
        </View>
      </View>
      {alerts.length > 0 && (
        <View style={styles.alerts} accessibilityRole="alert">
          {alerts.map(([kind, n]) => (
            <View key={kind} style={styles.alertRow}>
              <Icon name={reportKinds[kind].icon} size={16} color={colors.warningText} />
              <Text style={styles.alertText}>
                {reportKinds[kind].label}
                {n > 1 ? ` (${n} avisos)` : ''}
              </Text>
            </View>
          ))}
          {availability?.adjusted_by_reports && (
            <Text style={styles.alertSub}>A chance foi reduzida por causa deste reporte.</Text>
          )}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: space.md - 2 },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.lg },
  text: { flex: 1, gap: space.xs },
  region: { ...type.overline, fontSize: 13 },
  level: { fontSize: 19, fontWeight: '800' },
  detail: { ...type.caption, lineHeight: 18 },
  live: { flexDirection: 'row', alignItems: 'center', gap: space.xs + 2, marginTop: 2 },
  dot: { width: 8, height: 8, borderRadius: 4 },
  liveText: { fontSize: 11, color: colors.textMuted },
  alerts: { backgroundColor: colors.warningSoft, borderRadius: radius.sm + 2, padding: space.md - 2, gap: space.xs },
  alertRow: { flexDirection: 'row', alignItems: 'center', gap: space.xs + 2 },
  alertText: { fontSize: 13, fontWeight: '600', color: colors.warningText },
  alertSub: { fontSize: 12, color: colors.warning },
});
