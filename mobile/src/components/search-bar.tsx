/**
 * "Para onde você vai?" A busca é feita ao confirmar (teclado "buscar"), não a cada
 * letra: a política do Nominatim proíbe autocompletar.
 */
import { useState } from 'react';
import { ActivityIndicator, Keyboard, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import { api } from '@/lib/api';
import { colors, radius, shadow } from '@/lib/theme';
import type { Destination, GeocodeResult } from '@/lib/types';

export function SearchBar({ cityId, onSelect }: { cityId?: number; onSelect: (d: Destination) => void }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<GeocodeResult[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function search() {
    const q = query.trim();
    if (q.length < 3) return;
    Keyboard.dismiss();
    setLoading(true);
    setError(null);
    try {
      const found = await api.geocodeSearch(q, cityId);
      setResults(found);
      if (found.length === 0) setError('Nenhum lugar encontrado. Tente outro nome ou toque e segure no mapa.');
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  function choose(r: GeocodeResult) {
    setResults(null);
    setQuery(r.label);
    onSelect({ latitude: r.latitude, longitude: r.longitude, label: r.label });
  }

  return (
    <View style={styles.wrapper}>
      <View style={styles.bar}>
        <Text style={styles.icon}>⌕</Text>
        <TextInput
          value={query}
          onChangeText={(t) => {
            setQuery(t);
            setResults(null);
            setError(null);
          }}
          placeholder="Para onde você vai?"
          placeholderTextColor={colors.textMuted}
          returnKeyType="search"
          onSubmitEditing={search}
          style={styles.input}
        />
        {loading ? (
          <ActivityIndicator color={colors.primary} />
        ) : query ? (
          <Pressable
            hitSlop={10}
            onPress={() => {
              setQuery('');
              setResults(null);
              setError(null);
            }}>
            <Text style={styles.clear}>✕</Text>
          </Pressable>
        ) : null}
      </View>
      {(!!results?.length || !!error) && (
        <View style={styles.results}>
          {error && <Text style={styles.error}>{error}</Text>}
          {results?.map((r, i) => (
            <Pressable key={`${r.latitude},${r.longitude},${i}`} onPress={() => choose(r)} style={styles.result}>
              <Text style={styles.resultTitle} numberOfLines={1}>
                {r.label}
              </Text>
              {r.full_label && (
                <Text style={styles.resultSub} numberOfLines={1}>
                  {r.full_label}
                </Text>
              )}
            </Pressable>
          ))}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: 8 },
  bar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: '#fff',
    borderRadius: radius.lg,
    paddingHorizontal: 16,
    height: 54,
    ...shadow,
  },
  icon: { fontSize: 22, color: colors.textMuted },
  input: { flex: 1, fontSize: 17, color: colors.text },
  clear: { fontSize: 16, color: colors.textMuted, padding: 4 },
  results: { backgroundColor: '#fff', borderRadius: radius.md, overflow: 'hidden', ...shadow },
  result: { paddingHorizontal: 16, paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: colors.border },
  resultTitle: { fontSize: 15, fontWeight: '600', color: colors.text },
  resultSub: { fontSize: 12, color: colors.textMuted, marginTop: 2 },
  error: { padding: 14, color: colors.textMuted, fontSize: 14 },
});
