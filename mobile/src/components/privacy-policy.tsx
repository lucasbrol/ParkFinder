/** Texto da Política de Privacidade, vindo do servidor (fonte única da versão vigente). */
import { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';

import { api } from '@/lib/api';
import { colors } from '@/lib/theme';
import type { PrivacyPolicy } from '@/lib/types';

export function PrivacyPolicyText({ policy: given }: { policy?: PrivacyPolicy | null }) {
  const [loaded, setLoaded] = useState<PrivacyPolicy | null>(null);
  const [error, setError] = useState<string | null>(null);
  const policy = given ?? loaded;

  useEffect(() => {
    if (given) return;
    api
      .privacyPolicy()
      .then(setLoaded)
      .catch((e: Error) => setError(e.message));
  }, [given]);

  if (error && !policy) return <Text style={styles.error}>{error}</Text>;
  if (!policy) return <ActivityIndicator color={colors.primary} style={styles.spinner} />;

  return (
    <View style={styles.container}>
      <Text style={styles.version}>Versão {policy.version}</Text>
      {policy.sections.map((s) => (
        <View key={s.title} style={styles.section}>
          <Text style={styles.title}>{s.title}</Text>
          <Text style={styles.body}>{s.body}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  spinner: { marginVertical: 24 },
  container: { gap: 14 },
  version: { fontSize: 12, color: colors.textMuted },
  section: { gap: 4 },
  title: { fontSize: 16, fontWeight: '700', color: colors.text },
  body: { fontSize: 14, lineHeight: 20, color: colors.text },
  error: { color: colors.danger, fontSize: 14 },
});
