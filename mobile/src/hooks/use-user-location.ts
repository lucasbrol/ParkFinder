/** Localização do usuário em primeiro plano (o Expo Go não permite localização em segundo plano). */
import * as Location from 'expo-location';
import { useEffect, useState } from 'react';

export interface UserPosition {
  latitude: number;
  longitude: number;
  accuracy: number | null;
}

export function useUserLocation() {
  const [position, setPosition] = useState<UserPosition | null>(null);
  const [denied, setDenied] = useState(false);

  useEffect(() => {
    let sub: Location.LocationSubscription | null = null;
    let cancelled = false;
    (async () => {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== Location.PermissionStatus.GRANTED) {
        setDenied(true);
        return;
      }
      const watch = await Location.watchPositionAsync(
        { accuracy: Location.Accuracy.High, distanceInterval: 15 },
        (loc) =>
          setPosition({
            latitude: loc.coords.latitude,
            longitude: loc.coords.longitude,
            accuracy: loc.coords.accuracy ?? null,
          }),
      );
      if (cancelled) watch.remove();
      else sub = watch;
    })();
    return () => {
      cancelled = true;
      sub?.remove();
    };
  }, []);

  return { position, denied };
}
