/** Confirmação da exclusão da conta: explica o que acontece e pede a senha. */
import { useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, StyleSheet, Text, View } from 'react-native';

import { Button, Field } from '@/components/ui';
import { colors, radius, space, type } from '@/lib/theme';

export function DeleteAccountModal({
  visible,
  onConfirm,
  onClose,
}: {
  visible: boolean;
  onConfirm: (password: string) => Promise<void>;
  onClose: () => void;
}) {
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function close() {
    setPassword('');
    setError(null);
    onClose();
  }

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      await onConfirm(password);
      setPassword('');
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={close}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.backdrop}>
        <View style={styles.card}>
          <Text style={styles.title}>Excluir minha conta</Text>
          <Text style={styles.text}>
            Seus dados de cadastro e favoritos serão apagados. Suas respostas continuam ajudando outros motoristas,
            mas ficam anônimas e com a posição arredondada (cerca de 100 m). Não é possível desfazer.
          </Text>
          <Field label="Confirme sua senha" value={password} onChangeText={setPassword} secureTextEntry />
          {error && (
            <Text style={styles.error} accessibilityRole="alert">
              {error}
            </Text>
          )}
          <View style={styles.actions}>
            <Button title="Cancelar" variant="secondary" onPress={close} style={styles.flex} />
            <Button
              title="Excluir"
              icon="trash"
              variant="danger"
              onPress={confirm}
              loading={busy}
              disabled={!password}
              style={styles.flex}
            />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  backdrop: { flex: 1, backgroundColor: colors.overlay, justifyContent: 'center', padding: space.xl },
  card: { backgroundColor: colors.card, borderRadius: radius.lg, padding: space.xl, gap: space.md + 2 },
  title: { ...type.title, fontSize: 20 },
  text: { ...type.caption, fontSize: 14, lineHeight: 20 },
  error: { color: colors.danger, fontSize: 14 },
  actions: { flexDirection: 'row', gap: space.md - 2 },
});
