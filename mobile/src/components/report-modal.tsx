/** "Reportar algo": o motorista escolhe o tipo de evento no lugar onde está. */
import { useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, StyleSheet, Text, View } from 'react-native';

import { Icon } from '@/components/icon';
import { Button, Field } from '@/components/ui';
import { haptics } from '@/lib/haptics';
import { colors, radius, reportKinds, space, type } from '@/lib/theme';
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
    } catch {
      /* o erro já foi mostrado por quem enviou */
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={close}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.handle} />
          <Text style={type.title} accessibilityRole="header">
            O que está acontecendo aqui?
          </Text>
          <Text style={type.caption}>O aviso usa a sua posição atual e some sozinho em algumas horas.</Text>
          <View style={styles.grid} accessibilityRole="radiogroup">
            {KINDS.map((k) => {
              const selected = kind === k;
              return (
                <Pressable
                  key={k}
                  onPress={() => {
                    haptics.select();
                    setKind(k);
                  }}
                  style={({ pressed }) => [styles.option, selected && styles.optionSelected, pressed && styles.pressed]}
                  accessibilityRole="radio"
                  accessibilityLabel={`${reportKinds[k].label}. ${reportKinds[k].hint}`}
                  accessibilityState={{ selected }}>
                  <View style={[styles.optionIcon, selected && styles.optionIconSelected]}>
                    <Icon
                      name={reportKinds[k].icon}
                      size={20}
                      color={selected ? colors.textOnPrimary : colors.warningText}
                    />
                  </View>
                  <Text style={styles.optionLabel}>{reportKinds[k].label}</Text>
                  <Text style={styles.optionHint}>{reportKinds[k].hint}</Text>
                </Pressable>
              );
            })}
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
            <Button title="Cancelar" variant="secondary" onPress={close} style={styles.flex} />
            <Button title="Reportar" icon="send" onPress={send} loading={busy} disabled={!kind} style={styles.flex} />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  backdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: colors.overlay },
  sheet: {
    backgroundColor: colors.card,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    padding: space.xl,
    paddingTop: space.sm,
    paddingBottom: space.xxl + space.sm,
    gap: space.md + 2,
  },
  handle: { alignSelf: 'center', width: 40, height: 5, borderRadius: 3, backgroundColor: colors.border },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.md - 2 },
  option: {
    width: '48%',
    borderWidth: 1.5,
    borderColor: colors.border,
    borderRadius: radius.md,
    padding: space.md,
    gap: space.xs,
  },
  optionSelected: { borderColor: colors.primary, backgroundColor: colors.primarySoft },
  pressed: { opacity: 0.85 },
  optionIcon: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.warningSoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  optionIconSelected: { backgroundColor: colors.primary },
  optionLabel: { ...type.subtitle, fontSize: 14 },
  optionHint: { fontSize: 11, color: colors.textMuted },
  actions: { flexDirection: 'row', gap: space.md - 2 },
});
