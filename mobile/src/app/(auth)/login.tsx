import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Icon } from '@/components/icon';
import { Button, Field } from '@/components/ui';
import { API_URL } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { colors, shadow, space, type } from '@/lib/theme';

export default function LoginScreen() {
  const { signIn } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!email || !password) return Alert.alert('Preencha e-mail e senha');
    setBusy(true);
    try {
      await signIn(email, password);
    } catch (e) {
      Alert.alert('Não foi possível entrar', (e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.flex}>
        <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
          <View style={styles.brand}>
            <View style={styles.logo} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
              <Icon name="car-sport" size={40} color={colors.textOnPrimary} />
              <View style={styles.logoPin}>
                <Icon name="location" size={18} color={colors.primary} />
              </View>
            </View>
            <Text style={type.display} accessibilityRole="header">
              ParkFinder
            </Text>
            <Text style={styles.subtitle}>Saiba a chance de estacionar antes de sair de casa.</Text>
          </View>

          <Field
            label="E-mail"
            value={email}
            onChangeText={setEmail}
            autoCapitalize="none"
            keyboardType="email-address"
            autoComplete="email"
            placeholder="voce@exemplo.com"
          />
          <Field
            label="Senha"
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            autoComplete="password"
            onSubmitEditing={submit}
          />
          <Button title="Entrar" icon="log-in-outline" onPress={submit} loading={busy} />

          <Button title="Criar conta" variant="ghost" onPress={() => router.push('/register')} />
          <Text style={styles.server}>Servidor: {API_URL}</Text>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  flex: { flex: 1 },
  container: { padding: space.xxl, gap: space.lg, flexGrow: 1, justifyContent: 'center' },
  brand: { alignItems: 'center', gap: space.sm, marginBottom: space.lg },
  logo: {
    width: 80,
    height: 80,
    borderRadius: 24,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadow.md,
  },
  logoPin: {
    position: 'absolute',
    right: -6,
    top: -6,
    width: 30,
    height: 30,
    borderRadius: 15,
    backgroundColor: colors.card,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadow.sm,
  },
  subtitle: { ...type.bodyMuted, textAlign: 'center' },
  server: { fontSize: 11, color: colors.textMuted, textAlign: 'center', marginTop: space.sm },
});
