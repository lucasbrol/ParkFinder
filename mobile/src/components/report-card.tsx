/** Reporte tocado no mapa: detalhes e "ainda está aí?" (ou "encerrar", se for seu). */
import { useState } from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';

import { Icon } from '@/components/icon';
import { Button, IconButton } from '@/components/ui';
import { api } from '@/lib/api';
import { haptics } from '@/lib/haptics';
import { colors, reportKinds, space, type } from '@/lib/theme';
import type { Report } from '@/lib/types';

function minutesAgo(iso: string) {
  const min = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (min < 1) return 'agora';
  if (min < 60) return `há ${min} min`;
  return `há ${Math.floor(min / 60)} h ${min % 60} min`;
}

export function ReportCard({
  report,
  onChanged,
  onClose,
}: {
  report: Report;
  onChanged: (updated: Report | null) => void;
  onClose: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const kind = reportKinds[report.kind];

  async function run(action: () => Promise<Report | null>) {
    setBusy(true);
    try {
      onChanged(await action());
      haptics.success();
    } catch (e) {
      haptics.error();
      Alert.alert('Não foi possível enviar', (e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <View style={styles.icon}>
          <Icon name={kind.icon} size={24} color={colors.warningText} />
        </View>
        <View style={styles.flex}>
          <Text style={type.heading}>{kind.label}</Text>
          <Text style={type.small}>
            {minutesAgo(report.created_at)}
            {report.confirmations > 0 ? ` · ${report.confirmations} confirmaram` : ''}
            {report.mine ? ' · reportado por você' : ''}
          </Text>
        </View>
        <IconButton icon="close" label="Fechar" size={36} floating={false} color={colors.textMuted} onPress={onClose} />
      </View>
      {report.note && <Text style={styles.note}>“{report.note}”</Text>}

      {report.mine ? (
        <Button
          title="Já foi resolvido (encerrar)"
          icon="checkmark-done"
          variant="secondary"
          loading={busy}
          onPress={() => run(async () => (await api.closeReport(report.id), null))}
        />
      ) : report.my_vote != null ? (
        <View style={styles.thanksRow}>
          <Icon name="checkmark-circle" size={18} color={colors.success} />
          <Text style={styles.thanks}>Obrigado por responder!</Text>
        </View>
      ) : (
        <>
          <Text style={type.subtitle}>Ainda está aí?</Text>
          <View style={styles.actions}>
            <Button
              title="Não está mais"
              variant="secondary"
              style={styles.flex}
              disabled={busy}
              onPress={() => run(() => api.voteReport(report.id, false))}
            />
            <Button
              title="Sim, continua"
              style={styles.flex}
              disabled={busy}
              onPress={() => run(() => api.voteReport(report.id, true))}
            />
          </View>
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  container: { gap: space.md },
  header: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  icon: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.warningSoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  note: { ...type.body, fontStyle: 'italic' },
  actions: { flexDirection: 'row', gap: space.md - 2 },
  thanksRow: { flexDirection: 'row', alignItems: 'center', gap: space.xs + 2 },
  thanks: { fontSize: 14, color: colors.success, fontWeight: '600' },
});
