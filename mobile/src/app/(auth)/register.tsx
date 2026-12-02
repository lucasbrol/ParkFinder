import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button, Checkbox, Field } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { haptics } from '@/lib/haptics';
import { colors, space, type } from '@/lib/theme';

export default function RegisterScreen() {
  const { signUp } = useAuth();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [accepted, setAccepted] = useState(false);

  async function submit() {
    if (name.trim().length < 2) return Alert.alert('Informe seu nome');
    if (password.length < 8) return Alert.alert('A senha precisa ter pelo menos 8 caracteres');
    if (!accepted) return Alert.alert('Aceite a Política de Privacidade para criar a conta');
    setBusy(true);
    try {
      await signUp(name, email, password);
    } catch (e) {
      Alert.alert('Não foi possível criar a conta', (e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.flex}>
        <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
          <Text style={type.display} accessibilityRole="header">
            Criar conta
          </Text>
          <Text style={type.bodyMuted}>
            Suas respostas ajudam outros motoristas a encontrar vaga. Guardamos só o necessário (LGPD).
          </Text>
          <Field label="Nome" value={name} onChangeText={setName} autoComplete="name" />
          <Field
            label="E-mail"
            value={email}
            onChangeText={setEmail}
            autoCapitalize="none"
            keyboardType="email-address"
            autoComplete="email"
          />
          <Field
            label="Senha (mínimo 8 caracteres)"
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            autoComplete="new-password"
            onSubmitEditing={submit}
          />
          <Checkbox
            checked={accepted}
            onChange={(v) => {
              haptics.select();
              setAccepted(v);
            }}>
            <Text style={styles.consentText}>
              Li e aceito a{' '}
              <Text style={styles.link} accessibilityRole="link" onPress={() => router.push('/privacy')}>
                Política de Privacidade
              </Text>
              .
            </Text>
          </Checkbox>
          <Button title="Criar conta" icon="person-add" onPress={submit} loading={busy} disabled={!accepted} />
          <Button title="Já tenho conta" variant="ghost" onPress={() => router.back()} />
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  flex: { flex: 1 },
  container: { padding: space.xxl, gap: space.lg, flexGrow: 1, justifyContent: 'center' },
  consentText: { ...type.body, fontSize: 14 },
  link: { color: colors.primary, fontWeight: '700', textDecorationLine: 'underline' },
});
