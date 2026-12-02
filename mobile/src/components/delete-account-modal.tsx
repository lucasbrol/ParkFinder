/** Confirmação da exclusão da conta: explica o que acontece e pede a senha. */
import { useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, StyleSheet, Text, View } from 'react-native';

import { Button, Field } from '@/components/ui';
import { colors, radius } from '@/lib/theme';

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
          {error && <Text style={styles.error}>{error}</Text>}
          <View style={styles.actions}>
            <Button title="Cancelar" variant="secondary" onPress={close} style={{ flex: 1 }} />
            <Button
              title="Excluir"
              variant="danger"
              onPress={confirm}
              loading={busy}
              disabled={!password}
              style={{ flex: 1 }}
            />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: 'rgba(15,23,42,0.5)', justifyContent: 'center', padding: 20 },
  card: { backgroundColor: '#fff', borderRadius: radius.lg, padding: 20, gap: 14 },
  title: { fontSize: 20, fontWeight: '800', color: colors.text },
  text: { fontSize: 14, lineHeight: 20, color: colors.textMuted },
  error: { color: colors.danger, fontSize: 14 },
  actions: { flexDirection: 'row', gap: 10 },
});
