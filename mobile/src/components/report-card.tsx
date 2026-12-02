/** Reporte tocado no mapa: detalhes e "ainda está aí?" (ou "encerrar", se for seu). */
import { useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';

import { Button } from '@/components/ui';
import { api } from '@/lib/api';
import { colors, reportKinds } from '@/lib/theme';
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
    } catch (e) {
      Alert.alert('Não foi possível enviar', (e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.icon}>{kind.icon}</Text>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{kind.label}</Text>
          <Text style={styles.meta}>
            {minutesAgo(report.created_at)}
            {report.confirmations > 0 ? ` · ${report.confirmations} confirmaram` : ''}
            {report.mine ? ' · reportado por você' : ''}
          </Text>
        </View>
        <Pressable hitSlop={12} onPress={onClose} accessibilityLabel="Fechar">
          <Text style={styles.close}>✕</Text>
        </Pressable>
      </View>
      {report.note && <Text style={styles.note}>“{report.note}”</Text>}

      {report.mine ? (
        <Button
          title="Já foi resolvido (encerrar)"
          variant="secondary"
          loading={busy}
          onPress={() => run(async () => (await api.closeReport(report.id), null))}
        />
      ) : report.my_vote != null ? (
        <Text style={styles.thanks}>Obrigado por responder!</Text>
      ) : (
        <>
          <Text style={styles.question}>Ainda está aí?</Text>
          <View style={styles.actions}>
            <Button
              title="Não está mais"
              variant="secondary"
              style={{ flex: 1 }}
              disabled={busy}
              onPress={() => run(() => api.voteReport(report.id, false))}
            />
            <Button
              title="Sim, continua"
              style={{ flex: 1 }}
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
  container: { gap: 12 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  icon: { fontSize: 30 },
  title: { fontSize: 18, fontWeight: '800', color: colors.text },
  meta: { fontSize: 12, color: colors.textMuted },
  close: { fontSize: 18, color: colors.textMuted },
  note: { fontSize: 14, color: colors.text, fontStyle: 'italic' },
  question: { fontSize: 15, fontWeight: '700', color: colors.text },
  actions: { flexDirection: 'row', gap: 10 },
  thanks: { fontSize: 14, color: colors.success, fontWeight: '600' },
});
