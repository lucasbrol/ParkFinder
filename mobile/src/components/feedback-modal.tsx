/**
 * Pergunta binária do crowdsensing e o retorno imediato ao motorista
 * (pontos ganhos e impacto), que é o principal incentivo à participação.
 */
import { useState } from 'react';
import { Modal, StyleSheet, Text, View } from 'react-native';

import { Icon } from '@/components/icon';
import { Button } from '@/components/ui';
import { colors, radius, space, type } from '@/lib/theme';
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
              <View style={styles.successIcon}>
                <Icon name="checkmark-circle" size={48} color={colors.success} />
              </View>
              <Text style={styles.title} accessibilityRole="header">
                Obrigado!
              </Text>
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
              <Button title="Continuar" onPress={close} style={styles.continue} />
            </View>
          ) : (
            <>
              <View style={styles.handle} />
              <Text style={styles.title} accessibilityRole="header">
                {copy.title}
              </Text>
              {subtitle && <Text style={styles.muted}>{subtitle}</Text>}
              <View style={styles.answers}>
                <Button
                  big
                  variant="success"
                  icon="thumbs-up"
                  title={copy.yes}
                  onPress={() => answer(true)}
                  loading={sending === true}
                  disabled={sending === false}
                  style={styles.flex}
                />
                <Button
                  big
                  variant="danger"
                  icon="thumbs-down"
                  title={copy.no}
                  onPress={() => answer(false)}
                  loading={sending === false}
                  disabled={sending === true}
                  style={styles.flex}
                />
              </View>
              {error && (
                <Text style={styles.error} accessibilityRole="alert">
                  {error}
                </Text>
              )}
              <Button title="Agora não" variant="ghost" onPress={close} />
            </>
          )}
        </View>
      </View>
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
    padding: space.xxl,
    paddingTop: space.sm,
    paddingBottom: space.xxl + space.md,
    gap: space.md + 2,
  },
  handle: { alignSelf: 'center', width: 40, height: 5, borderRadius: 3, backgroundColor: colors.border },
  center: { alignItems: 'center', gap: space.sm, paddingTop: space.lg },
  successIcon: {
    width: 76,
    height: 76,
    borderRadius: 38,
    backgroundColor: '#DCFCE7',
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: { ...type.title, fontSize: 24, textAlign: 'center' },
  points: { fontSize: 32, fontWeight: '800', color: colors.success },
  muted: { ...type.bodyMuted, textAlign: 'center' },
  impact: { ...type.body, textAlign: 'center', marginTop: space.xs },
  answers: { flexDirection: 'row', gap: space.md },
  error: { color: colors.danger, textAlign: 'center' },
  continue: { alignSelf: 'stretch', marginTop: space.sm },
});
