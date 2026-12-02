/**
 * "Para onde você vai?" Ao tocar no campo, mostra os favoritos (Casa, Trabalho...) e os
 * destinos recentes, como no Waze: um toque e a viagem está escolhida.
 *
 * A busca de endereço é feita ao confirmar (teclado "buscar"), não a cada letra:
 * a política do Nominatim proíbe autocompletar.
 */
import { useState } from 'react';
import { ActivityIndicator, Keyboard, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { api } from '@/lib/api';
import { colors, PLACE_ICON, radius, shadow } from '@/lib/theme';
import type { Destination, GeocodeResult, RecentDestination, SavedPlace } from '@/lib/types';

const MAX_RECENTS = 5;

export function SearchBar({ cityId, onSelect }: { cityId?: number; onSelect: (d: Destination) => void }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<GeocodeResult[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [focused, setFocused] = useState(false);
  const [places, setPlaces] = useState<SavedPlace[]>([]);
  const [recents, setRecents] = useState<RecentDestination[]>([]);

  function loadShortcuts() {
    // Sempre atualizados ao abrir (um favorito pode ter sido salvo agora há pouco).
    api.places().then(setPlaces).catch(() => {});
    api.recentDestinations().then(setRecents).catch(() => {});
  }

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

  function pick(d: Destination) {
    Keyboard.dismiss();
    setFocused(false);
    setResults(null);
    setQuery(d.label);
    onSelect(d);
  }

  function clear() {
    setQuery('');
    setResults(null);
    setError(null);
  }

  const showShortcuts = focused && !query && !results && (places.length > 0 || recents.length > 0);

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
          onFocus={() => {
            setFocused(true);
            loadShortcuts();
          }}
          placeholder="Para onde você vai?"
          placeholderTextColor={colors.textMuted}
          returnKeyType="search"
          onSubmitEditing={search}
          style={styles.input}
        />
        {loading ? (
          <ActivityIndicator color={colors.primary} />
        ) : query || focused ? (
          <Pressable
            hitSlop={10}
            accessibilityLabel={query ? 'Limpar busca' : 'Fechar'}
            onPress={() => {
              if (query) return clear();
              Keyboard.dismiss();
              setFocused(false);
            }}>
            <Text style={styles.clear}>✕</Text>
          </Pressable>
        ) : null}
      </View>

      {showShortcuts && (
        <ScrollView style={styles.results} keyboardShouldPersistTaps="handled">
          {places.map((p) => (
            <Pressable
              key={`p${p.id}`}
              style={styles.result}
              onPress={() => pick({ latitude: p.latitude, longitude: p.longitude, label: p.label ?? p.name })}>
              <Text style={styles.rowIcon}>{PLACE_ICON[p.kind]}</Text>
              <View style={{ flex: 1 }}>
                <Text style={styles.resultTitle}>{p.name}</Text>
                {p.label && (
                  <Text style={styles.resultSub} numberOfLines={1}>
                    {p.label}
                  </Text>
                )}
              </View>
            </Pressable>
          ))}
          {recents.length > 0 && <Text style={styles.heading}>Recentes</Text>}
          {recents.slice(0, MAX_RECENTS).map((r) => (
            <Pressable
              key={`r${r.latitude},${r.longitude}`}
              style={styles.result}
              onPress={() => pick({ latitude: r.latitude, longitude: r.longitude, label: r.label ?? 'Destino recente' })}>
              <Text style={styles.rowIcon}>🕘</Text>
              <Text style={[styles.resultTitle, { flex: 1 }]} numberOfLines={1}>
                {r.label ?? 'Destino recente'}
              </Text>
            </Pressable>
          ))}
        </ScrollView>
      )}

      {(!!results?.length || !!error) && (
        <View style={styles.results}>
          {error && <Text style={styles.error}>{error}</Text>}
          {results?.map((r, i) => (
            <Pressable
              key={`${r.latitude},${r.longitude},${i}`}
              onPress={() => pick({ latitude: r.latitude, longitude: r.longitude, label: r.label })}
              style={styles.result}>
              <View style={{ flex: 1 }}>
                <Text style={styles.resultTitle} numberOfLines={1}>
                  {r.label}
                </Text>
                {r.full_label && (
                  <Text style={styles.resultSub} numberOfLines={1}>
                    {r.full_label}
                  </Text>
                )}
              </View>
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
  results: { backgroundColor: '#fff', borderRadius: radius.md, overflow: 'hidden', maxHeight: 340, ...shadow },
  result: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  rowIcon: { fontSize: 18 },
  heading: {
    paddingHorizontal: 16,
    paddingTop: 10,
    paddingBottom: 4,
    fontSize: 12,
    fontWeight: '700',
    color: colors.textMuted,
    textTransform: 'uppercase',
  },
  resultTitle: { fontSize: 15, fontWeight: '600', color: colors.text },
  resultSub: { fontSize: 12, color: colors.textMuted, marginTop: 2 },
  error: { padding: 14, color: colors.textMuted, fontSize: 14 },
});
