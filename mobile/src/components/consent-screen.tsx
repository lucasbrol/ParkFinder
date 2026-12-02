/** Pede o aceite da Política de Privacidade vigente (conta antiga ou política atualizada). */
import { useState } from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { PrivacyPolicyText } from '@/components/privacy-policy';
import { Button } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { colors } from '@/lib/theme';

export function ConsentScreen() {
  const { policy, acceptPolicy, signOut } = useAuth();
  const [busy, setBusy] = useState(false);

  async function accept() {
    setBusy(true);
    try {
      await acceptPolicy();
    } catch (e) {
      Alert.alert('Não foi possível registrar o aceite', (e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.heading}>Atualizamos a Política de Privacidade</Text>
        <Text style={styles.lead}>Leia e aceite para continuar usando o ParkFinder.</Text>
        <PrivacyPolicyText policy={policy} />
      </ScrollView>
      <View style={styles.footer}>
        <Button title="Li e aceito" onPress={accept} loading={busy} />
        <Button title="Agora não (sair)" variant="ghost" onPress={signOut} />
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  container: { padding: 20, gap: 16 },
  heading: { fontSize: 22, fontWeight: '800', color: colors.text },
  lead: { fontSize: 15, color: colors.textMuted },
  footer: { padding: 16, gap: 6, borderTopWidth: 1, borderTopColor: colors.border, backgroundColor: '#fff' },
});
