import { StyleSheet, Text, View } from 'react-native';

import { formatDistance } from '@/lib/geo';
import { colors } from '@/lib/theme';
import type { ParkingLot } from '@/lib/types';

export function lotColor(lot: ParkingLot): string {
  if (lot.fee === true) return '#D97706';
  if (lot.fee === false) return '#16A34A';
  return '#475569';
}

export function lotFeeText(lot: ParkingLot): string {
  if (lot.fee === true) return lot.price_info ? `Pago · ${lot.price_info}` : 'Pago';
  if (lot.fee === false) return 'Gratuito';
  return 'Cobrança não informada';
}

export function lotName(lot: ParkingLot): string {
  return lot.name ?? 'Estacionamento';
}

/** Ícone "P" usado no mapa e nas listas (verde = gratuito, laranja = pago, cinza = desconhecido). */
export function LotBadge({ lot, size = 26 }: { lot: ParkingLot; size?: number }) {
  return (
    <View style={[styles.badge, { width: size, height: size, borderRadius: size / 4, backgroundColor: lotColor(lot) }]}>
      <Text style={[styles.badgeText, { fontSize: size * 0.55 }]}>{lot.fee === true ? '$' : 'P'}</Text>
    </View>
  );
}

export function ParkingLotRow({ lot }: { lot: ParkingLot }) {
  return (
    <View style={styles.row}>
      <LotBadge lot={lot} />
      <View style={styles.flex}>
        <Text style={styles.name} numberOfLines={1}>
          {lotName(lot)}
        </Text>
        <Text style={styles.sub} numberOfLines={1}>
          {lotFeeText(lot)}
          {lot.capacity ? ` · ${lot.capacity} vagas` : ''}
        </Text>
      </View>
      {lot.distance_m != null && <Text style={styles.distance}>{formatDistance(lot.distance_m)}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  badge: { alignItems: 'center', justifyContent: 'center', borderWidth: 2, borderColor: '#fff' },
  badgeText: { color: '#fff', fontWeight: '800' },
  row: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 6 },
  name: { fontSize: 15, fontWeight: '600', color: colors.text },
  sub: { fontSize: 13, color: colors.textMuted },
  distance: { fontSize: 13, color: colors.textMuted, fontWeight: '600' },
});
