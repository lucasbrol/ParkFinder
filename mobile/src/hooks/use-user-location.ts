/**
 * Localização do usuário em primeiro plano (o Expo Go não permite segundo plano).
 *
 * Guarda o estado, não só as coordenadas, para a tela distinguir "ainda carregando"
 * de "permissão negada" e mostrar um aviso útil (com atalho para os Ajustes).
 */
import * as Location from 'expo-location';
import { useCallback, useEffect, useState } from 'react';
import { AppState } from 'react-native';

export interface UserPosition {
  latitude: number;
  longitude: number;
  accuracy: number | null;
}

/** loading: pedindo permissão / esperando o GPS; denied: o usuário negou; unavailable: serviço desligado ou erro. */
export type LocationStatus = 'loading' | 'granted' | 'denied' | 'unavailable';

export function useUserLocation() {
  const [position, setPosition] = useState<UserPosition | null>(null);
  const [status, setStatus] = useState<LocationStatus>('loading');
  const [attempt, setAttempt] = useState(0);

  /** Tenta de novo (ex.: o usuário voltou dos Ajustes depois de liberar a localização). */
  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    let sub: Location.LocationSubscription | null = null;
    let active = true;
    (async () => {
      try {
        const { status: permission } = await Location.requestForegroundPermissionsAsync();
        if (!active) return;
        if (permission !== Location.PermissionStatus.GRANTED) {
          setStatus('denied');
          return;
        }
        if (!(await Location.hasServicesEnabledAsync())) {
          if (active) setStatus('unavailable');
          return;
        }
        const watch = await Location.watchPositionAsync(
          { accuracy: Location.Accuracy.High, distanceInterval: 15 },
          (loc) => {
            setStatus('granted');
            setPosition({
              latitude: loc.coords.latitude,
              longitude: loc.coords.longitude,
              accuracy: loc.coords.accuracy ?? null,
            });
          },
        );
        if (active) sub = watch;
        else watch.remove();
      } catch {
        if (active) setStatus('unavailable');
      }
    })();
    return () => {
      active = false;
      sub?.remove();
    };
  }, [attempt]);

  // Ao voltar para o app (por exemplo, dos Ajustes), tenta de novo se estava sem localização.
  useEffect(() => {
    const appState = AppState.addEventListener('change', (state) => {
      if (state === 'active' && (status === 'denied' || status === 'unavailable')) retry();
    });
    return () => appState.remove();
  }, [status, retry]);

  return { position, status, retry };
}
