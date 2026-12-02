/**
 * Abas do app. Usa as abas JavaScript (não as nativas): com elas a tela termina
 * acima da barra de abas, então os cartões e botões do mapa nunca ficam por baixo dela.
 */
import { Tabs } from 'expo-router/js-tabs';
import type { ColorValue } from 'react-native';

import { ConsentScreen } from '@/components/consent-screen';
import { Icon, type IconName } from '@/components/icon';
import { useAuth } from '@/lib/auth';
import { colors } from '@/lib/theme';

function tabIcon(active: IconName, inactive: IconName) {
  function TabIcon({ color, size, focused }: { color: ColorValue; size: number; focused: boolean }) {
    return <Icon name={focused ? active : inactive} size={size} color={String(color)} />;
  }
  return TabIcon;
}

const MAP_ICON = tabIcon('map', 'map-outline');
const PROFILE_ICON = tabIcon('person-circle', 'person-circle-outline');

export default function AppTabs() {
  const { needsConsent } = useAuth();
  // Política nova (ou conta antiga sem aceite): pede o consentimento antes de usar o app (LGPD).
  if (needsConsent) return <ConsentScreen />;
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarStyle: { backgroundColor: colors.card, borderTopColor: colors.border },
        tabBarLabelStyle: { fontSize: 12, fontWeight: '600' },
      }}>
      <Tabs.Screen
        name="map"
        options={{ title: 'Mapa', tabBarIcon: MAP_ICON, tabBarAccessibilityLabel: 'Mapa: chance de estacionar' }}
      />
      <Tabs.Screen
        name="profile"
        options={{ title: 'Perfil', tabBarIcon: PROFILE_ICON, tabBarAccessibilityLabel: 'Perfil, pontos e privacidade' }}
      />
    </Tabs>
  );
}
