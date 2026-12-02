/**
 * Abas do app. Usa as abas JavaScript (não as nativas): com elas a tela termina
 * acima da barra de abas, então os cartões e botões do mapa nunca ficam por baixo dela.
 */
import { Tabs } from 'expo-router/js-tabs';
import { Image, type ColorValue, type ImageSourcePropType } from 'react-native';

import { ConsentScreen } from '@/components/consent-screen';
import { useAuth } from '@/lib/auth';
import { colors } from '@/lib/theme';

function icon(source: ImageSourcePropType) {
  function TabIcon({ color, size }: { color: ColorValue; size: number }) {
    return <Image source={source} style={{ width: size, height: size, tintColor: color }} />;
  }
  return TabIcon;
}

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
        tabBarStyle: { backgroundColor: '#fff', borderTopColor: colors.border },
        tabBarLabelStyle: { fontSize: 12, fontWeight: '600' },
      }}>
      <Tabs.Screen
        name="map"
        options={{ title: 'Mapa', tabBarIcon: icon(require('@/assets/images/tabIcons/home.png')) }}
      />
      <Tabs.Screen
        name="profile"
        options={{ title: 'Perfil', tabBarIcon: icon(require('@/assets/images/tabIcons/explore.png')) }}
      />
    </Tabs>
  );
}
