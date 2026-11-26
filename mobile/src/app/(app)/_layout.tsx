import { NativeTabs } from 'expo-router/native-tabs';

import { colors } from '@/lib/theme';

export default function AppTabs() {
  return (
    <NativeTabs
      backgroundColor="#fff"
      indicatorColor="#DBEAFE"
      labelStyle={{ selected: { color: colors.primary } }}>
      <NativeTabs.Trigger name="map">
        <NativeTabs.Trigger.Label>Mapa</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon src={require('@/assets/images/tabIcons/home.png')} renderingMode="template" />
      </NativeTabs.Trigger>
      <NativeTabs.Trigger name="profile">
        <NativeTabs.Trigger.Label>Perfil</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon src={require('@/assets/images/tabIcons/explore.png')} renderingMode="template" />
      </NativeTabs.Trigger>
    </NativeTabs>
  );
}
