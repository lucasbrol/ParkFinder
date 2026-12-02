/** "Reportar algo": o motorista escolhe o tipo de evento no lugar onde está. */
import { useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, StyleSheet, Text, View } from 'react-native';

import { Button, Field } from '@/components/ui';
import { colors, radius, reportKinds } from '@/lib/theme';
import type { ReportKind } from '@/lib/types';

const KINDS = Object.keys(reportKinds) as ReportKind[];

export function ReportModal({
  visible,
  onSubmit,
  onClose,
}: {
  visible: boolean;
  onSubmit: (kind: ReportKind, note?: string) => Promise<void>;
  onClose: () => void;
}) {
  const [kind, setKind] = useState<ReportKind | null>(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);

  function close() {
    setKind(null);
    setNote('');
    onClose();
  }

  async function send() {
    if (!kind) return;
    setBusy(true);
    try {
      await onSubmit(kind, note.trim() || undefined);
      close();
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={close}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.backdrop}>
        <View style={styles.sheet}>
          <Text style={styles.title}>O que está acontecendo aqui?</Text>
          <Text style={styles.subtitle}>O aviso usa a sua posição atual e some sozinho em algumas horas.</Text>
          <View style={styles.grid}>
            {KINDS.map((k) => (
              <Pressable
                key={k}
                onPress={() => setKind(k)}
                style={[styles.option, kind === k && styles.optionSelected]}
                accessibilityRole="radio"
                accessibilityState={{ selected: kind === k }}>
                <Text style={styles.optionIcon}>{reportKinds[k].icon}</Text>
                <Text style={styles.optionLabel}>{reportKinds[k].label}</Text>
                <Text style={styles.optionHint}>{reportKinds[k].hint}</Text>
              </Pressable>
            ))}
          </View>
          {kind && (
            <Field
              label="Detalhe (opcional)"
              value={note}
              onChangeText={setNote}
              maxLength={140}
              placeholder="Ex.: feira na praça até as 13h"
            />
          )}
          <View style={styles.actions}>
            <Button title="Cancelar" variant="secondary" onPress={close} style={{ flex: 1 }} />
            <Button title="Reportar" onPress={send} loading={busy} disabled={!kind} style={{ flex: 1 }} />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: 'rgba(15,23,42,0.45)' },
  sheet: {
    backgroundColor: '#fff',
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    padding: 20,
    paddingBottom: 32,
    gap: 14,
  },
  title: { fontSize: 20, fontWeight: '800', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textMuted },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  option: {
    width: '48%',
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    padding: 12,
    gap: 2,
  },
  optionSelected: { borderColor: colors.primary, backgroundColor: '#EFF6FF' },
  optionIcon: { fontSize: 24 },
  optionLabel: { fontSize: 14, fontWeight: '700', color: colors.text },
  optionHint: { fontSize: 11, color: colors.textMuted },
  actions: { flexDirection: 'row', gap: 10 },
});
