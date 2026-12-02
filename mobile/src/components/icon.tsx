/**
 * Ícone único do app (Ionicons, de @expo/vector-icons).
 *
 * A documentação do Expo avisa que @expo/vector-icons será descontinuado em favor de
 * @react-native-vector-icons. Como todo o app usa este componente, a troca futura
 * fica restrita a este arquivo.
 */
import Ionicons from '@expo/vector-icons/Ionicons';
import type { ComponentProps } from 'react';

import { colors } from '@/lib/theme';

export type IconName = ComponentProps<typeof Ionicons>['name'];

export function Icon({
  name,
  size = 22,
  color = colors.text,
}: {
  name: IconName;
  size?: number;
  color?: string;
}) {
  // Decorativo: quem usa o ícone em um botão dá o accessibilityLabel ao botão.
  return <Ionicons name={name} size={size} color={color} accessibilityElementsHidden importantForAccessibility="no" />;
}
