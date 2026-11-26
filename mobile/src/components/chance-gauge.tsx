/** Medidor circular da chance de estacionar (índice de disponibilidade da região). */
import { StyleSheet, Text, View } from 'react-native';
import Svg, { Circle } from 'react-native-svg';

import { colors, levels } from '@/lib/theme';
import type { AvailabilityLevel } from '@/lib/types';

export function ChanceGauge({
  level,
  index,
  size = 120,
}: {
  level: AvailabilityLevel | null;
  index: number | null;
  size?: number;
}) {
  const stroke = size * 0.11;
  const r = (size - stroke) / 2;
  const circumference = 2 * Math.PI * r;
  const known = level !== null && level !== 'insufficient' && index !== null;
  const value = known ? Math.max(0, Math.min(1, index)) : 0;
  const color = level ? levels[level].color : colors.textMuted;

  return (
    <View style={{ width: size, height: size }}>
      <Svg width={size} height={size}>
        <Circle cx={size / 2} cy={size / 2} r={r} stroke={colors.border} strokeWidth={stroke} fill="none" />
        {known && (
          <Circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            stroke={color}
            strokeWidth={stroke}
            fill="none"
            strokeLinecap="round"
            strokeDasharray={`${circumference} ${circumference}`}
            strokeDashoffset={circumference * (1 - value)}
            rotation={-90}
            origin={`${size / 2}, ${size / 2}`}
          />
        )}
      </Svg>
      <View style={StyleSheet.absoluteFill}>
        <View style={styles.center}>
          {known ? (
            <>
              <Text style={[styles.value, { color, fontSize: size * 0.27 }]}>{Math.round(value * 100)}%</Text>
              <Text style={[styles.caption, { fontSize: size * 0.1 }]}>de chance</Text>
            </>
          ) : (
            <Text style={[styles.unknown, { fontSize: size * 0.11 }]}>{level ? 'Poucos\ndados' : 'Fora das\nregiões'}</Text>
          )}
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  value: { fontWeight: '800' },
  caption: { color: colors.textMuted, marginTop: -2 },
  unknown: { color: colors.textMuted, textAlign: 'center', fontWeight: '600' },
});
