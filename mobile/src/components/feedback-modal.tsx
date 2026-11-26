/**
 * Pergunta binária do crowdsensing e o retorno imediato ao motorista
 * (pontos ganhos e impacto), que é o principal incentivo à participação.
 */
import { useState } from 'react';
import { Modal, StyleSheet, Text, View } from 'react-native';

import { Button } from '@/components/ui';
import { colors, radius } from '@/lib/theme';
import type { Progress } from '@/lib/types';

export type FeedbackMode = 'trip' | 'spontaneous';

const COPY: Record<FeedbackMode, { title: string; yes: string; no: string }> = {
  trip: { title: 'Conseguiu estacionar?', yes: 'Sim, consegui', no: 'Não consegui' },
  spontaneous: { title: 'Tem vaga onde você está agora?', yes: 'Sim, tem vaga', no: 'Não tem vaga' },
};

export function FeedbackModal({
  visible,
  mode,
  subtitle,
  onAnswer,
  onClose,
}: {
  visible: boolean;
  mode: FeedbackMode;
  subtitle?: string;
  /** Envia a resposta e devolve o progresso antes e depois (para mostrar a recompensa). */
  onAnswer: (found: boolean) => Promise<{ before: Progress | null; after: Progress | null }>;
  onClose: () => void;
}) {
  const [sending, setSending] = useState<boolean | null>(null);
  const [reward, setReward] = useState<{ before: Progress | null; after: Progress | null } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function answer(found: boolean) {
    setSending(found);
    setError(null);
    try {
      setReward(await onAnswer(found));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSending(null);
    }
  }

  function close() {
    setReward(null);
    setError(null);
    onClose();
  }

  const copy = COPY[mode];
  const gained = reward?.after && reward.before ? reward.after.points - reward.before.points : null;

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={close}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          {reward ? (
            <View style={styles.center}>
              <Text style={styles.emoji}>🎉</Text>
              <Text style={styles.title}>Obrigado!</Text>
              {gained !== null && gained > 0 ? (
                <Text style={styles.points}>+{gained} pontos</Text>
              ) : (
                <Text style={styles.muted}>Resposta registrada.</Text>
              )}
              {reward.after && (
                <>
                  <Text style={styles.muted}>
                    {reward.after.points} pontos · {reward.after.level}
                  </Text>
                  <Text style={styles.impact}>
                    {reward.after.helped_drivers > 0
                      ? `Suas informações já ajudaram ${reward.after.helped_drivers} ${reward.after.helped_drivers === 1 ? 'motorista' : 'motoristas'}.`
                      : 'Os próximos motoristas que buscarem esta região vão usar a sua resposta.'}
                  </Text>
                </>
              )}
              <Button title="Continuar" onPress={close} style={{ alignSelf: 'stretch', marginTop: 8 }} />
            </View>
          ) : (
            <>
              <Text style={styles.title}>{copy.title}</Text>
              {subtitle && <Text style={styles.muted}>{subtitle}</Text>}
              <View style={styles.answers}>
                <Button
                  big
                  variant="success"
                  title={copy.yes}
                  onPress={() => answer(true)}
                  loading={sending === true}
                  disabled={sending === false}
                  style={{ flex: 1 }}
                />
                <Button
                  big
                  variant="danger"
                  title={copy.no}
                  onPress={() => answer(false)}
                  loading={sending === false}
                  disabled={sending === true}
                  style={{ flex: 1 }}
                />
              </View>
              {error && <Text style={styles.error}>{error}</Text>}
              <Button title="Agora não" variant="ghost" onPress={close} />
            </>
          )}
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: 'rgba(15,23,42,0.45)' },
  sheet: {
    backgroundColor: '#fff',
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    padding: 24,
    paddingBottom: 36,
    gap: 14,
  },
  center: { alignItems: 'center', gap: 8 },
  emoji: { fontSize: 44 },
  title: { fontSize: 24, fontWeight: '800', color: colors.text, textAlign: 'center' },
  points: { fontSize: 32, fontWeight: '800', color: colors.success },
  muted: { fontSize: 15, color: colors.textMuted, textAlign: 'center' },
  impact: { fontSize: 15, color: colors.text, textAlign: 'center', marginTop: 4 },
  answers: { flexDirection: 'row', gap: 12 },
  error: { color: colors.danger, textAlign: 'center' },
});
