import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button, Field } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { colors } from '@/lib/theme';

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
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
          <Text style={styles.title}>Criar conta</Text>
          <Text style={styles.subtitle}>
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
          <View style={styles.consent}>
            <Pressable
              accessibilityRole="checkbox"
              accessibilityState={{ checked: accepted }}
              onPress={() => setAccepted((v) => !v)}
              hitSlop={8}
              style={[styles.box, accepted && styles.boxChecked]}>
              {accepted && <Text style={styles.check}>✓</Text>}
            </Pressable>
            <Text style={styles.consentText}>
              Li e aceito a{' '}
              <Text style={styles.link} onPress={() => router.push('/privacy')}>
                Política de Privacidade
              </Text>
              .
            </Text>
          </View>
          <Button title="Criar conta" onPress={submit} loading={busy} disabled={!accepted} />
          <Button title="Já tenho conta" variant="ghost" onPress={() => router.back()} />
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  container: { padding: 24, gap: 16, flexGrow: 1, justifyContent: 'center' },
  title: { fontSize: 28, fontWeight: '800', color: colors.text },
  subtitle: { fontSize: 15, color: colors.textMuted },
  consent: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  box: {
    width: 26,
    height: 26,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#fff',
  },
  boxChecked: { backgroundColor: colors.primary, borderColor: colors.primary },
  check: { color: '#fff', fontWeight: '800' },
  consentText: { flex: 1, fontSize: 14, color: colors.text },
  link: { color: colors.primary, fontWeight: '700', textDecorationLine: 'underline' },
});
