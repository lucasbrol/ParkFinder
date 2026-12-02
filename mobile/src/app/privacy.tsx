/** Política de Privacidade (acessível antes e depois do login). */
import { router } from 'expo-router';
import { ScrollView, StyleSheet, Text } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { PrivacyPolicyText } from '@/components/privacy-policy';
import { Button } from '@/components/ui';
import { colors } from '@/lib/theme';

export default function PrivacyScreen() {
  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.heading}>Política de Privacidade</Text>
        <PrivacyPolicyText />
        <Button title="Fechar" variant="secondary" onPress={() => router.back()} />
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  container: { padding: 20, gap: 18, paddingBottom: 40 },
  heading: { fontSize: 24, fontWeight: '800', color: colors.text },
});
