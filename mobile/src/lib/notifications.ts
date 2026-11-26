/**
 * Lembrete local para dar o feedback da viagem (agendado no próprio aparelho,
 * sem servidor de push; funciona no Expo Go).
 */
import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';

export const REMINDER_MINUTES = 20;

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldPlaySound: false,
    shouldSetBadge: false,
    shouldShowBanner: true,
    shouldShowList: true,
  }),
});

let permissionAsked = false;

async function ensurePermission(): Promise<boolean> {
  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync('default', {
      name: 'Lembretes',
      // Falso positivo do eslint-plugin-import: o enum é reexportado com `export *` e o tsc o resolve.
      // eslint-disable-next-line import/namespace
      importance: Notifications.AndroidImportance.DEFAULT,
    });
  }
  const current = await Notifications.getPermissionsAsync();
  if (current.granted) return true;
  if (permissionAsked) return false;
  permissionAsked = true;
  return (await Notifications.requestPermissionsAsync()).granted;
}

export async function scheduleFeedbackReminder(tripId: number, destination: string): Promise<string | null> {
  try {
    if (!(await ensurePermission())) return null;
    return await Notifications.scheduleNotificationAsync({
      content: {
        title: 'Conseguiu estacionar?',
        body: `Conte como foi perto de ${destination}. Leva 2 segundos e ajuda outros motoristas.`,
        data: { tripId },
      },
      trigger: { type: Notifications.SchedulableTriggerInputTypes.TIME_INTERVAL, seconds: REMINDER_MINUTES * 60 },
    });
  } catch {
    return null; // lembrete é opcional: nunca bloqueia a viagem
  }
}

export async function cancelReminder(id: string | null) {
  if (!id) return;
  try {
    await Notifications.cancelScheduledNotificationAsync(id);
  } catch {
    /* ignora */
  }
}

export function onReminderTapped(handler: (tripId: number) => void) {
  const sub = Notifications.addNotificationResponseReceivedListener((response) => {
    const tripId = response.notification.request.content.data?.tripId;
    if (typeof tripId === 'number') handler(tripId);
  });
  return () => sub.remove();
}
