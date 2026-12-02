/**
 * "Para onde você vai?" Ao tocar no campo, mostra os favoritos (Casa, Trabalho...) e os
 * destinos recentes, como no Waze: um toque e a viagem está escolhida.
 *
 * A busca de endereço é feita ao confirmar (teclado "buscar"), não a cada letra:
 * a política do Nominatim proíbe autocompletar.
 */
import { useState } from 'react';
import { ActivityIndicator, Keyboard, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { Icon } from '@/components/icon';
import { api } from '@/lib/api';
import { colors, FONT_SCALE_MAX, placeIcon, radius, shadow, space, type } from '@/lib/theme';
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
        <Icon name="search" size={22} color={colors.textMuted} />
        <TextInput
          accessibilityLabel="Para onde você vai? Buscar destino"
          maxFontSizeMultiplier={FONT_SCALE_MAX}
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
            accessibilityRole="button"
            accessibilityLabel={query ? 'Limpar busca' : 'Fechar sugestões'}
            onPress={() => {
              if (query) return clear();
              Keyboard.dismiss();
              setFocused(false);
            }}>
            <Icon name="close-circle" size={20} color={colors.textMuted} />
          </Pressable>
        ) : null}
      </View>

      {showShortcuts && (
        <ScrollView style={styles.results} keyboardShouldPersistTaps="handled">
          {places.map((p) => (
            <Pressable
              key={`p${p.id}`}
              style={styles.result}
              accessibilityRole="button"
              accessibilityLabel={`Ir para ${p.name}${p.label ? `, ${p.label}` : ''}`}
              onPress={() => pick({ latitude: p.latitude, longitude: p.longitude, label: p.label ?? p.name })}>
              <View style={styles.rowIcon}>
                <Icon name={placeIcon[p.kind]} size={18} color={colors.primary} />
              </View>
              <View style={styles.flex}>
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
              accessibilityRole="button"
              accessibilityLabel={`Destino recente: ${r.label ?? 'sem nome'}`}
              onPress={() => pick({ latitude: r.latitude, longitude: r.longitude, label: r.label ?? 'Destino recente' })}>
              <View style={[styles.rowIcon, styles.rowIconMuted]}>
                <Icon name="time-outline" size={18} color={colors.textMuted} />
              </View>
              <Text style={[styles.resultTitle, styles.flex]} numberOfLines={1}>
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
              accessibilityRole="button"
              accessibilityLabel={r.full_label ?? r.label}
              onPress={() => pick({ latitude: r.latitude, longitude: r.longitude, label: r.label })}
              style={styles.result}>
              <View style={[styles.rowIcon, styles.rowIconMuted]}>
                <Icon name="location-outline" size={18} color={colors.textMuted} />
              </View>
              <View style={styles.flex}>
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
  flex: { flex: 1 },
  wrapper: { gap: space.sm },
  bar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md - 2,
    backgroundColor: colors.card,
    borderRadius: radius.lg,
    paddingHorizontal: space.lg,
    minHeight: 54,
    ...shadow.md,
  },
  input: { flex: 1, fontSize: 17, color: colors.text, paddingVertical: space.md },
  results: { backgroundColor: colors.card, borderRadius: radius.md, overflow: 'hidden', maxHeight: 340, ...shadow.md },
  result: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
    paddingHorizontal: space.lg,
    paddingVertical: space.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  rowIcon: {
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: colors.primarySoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  rowIconMuted: { backgroundColor: colors.background },
  heading: { ...type.overline, paddingHorizontal: space.lg, paddingTop: space.md - 2, paddingBottom: space.xs },
  resultTitle: { fontSize: 15, fontWeight: '600', color: colors.text },
  resultSub: { ...type.small, marginTop: 2 },
  error: { ...type.bodyMuted, fontSize: 14, padding: 14 },
});
