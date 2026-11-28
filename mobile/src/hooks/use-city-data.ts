/**
 * Cidade atual, polígonos das regiões (baixados uma vez), níveis de disponibilidade
 * (atualizados a cada 30 s, sem geometria) e estacionamentos.
 */
import { useCallback, useEffect, useState } from 'react';
import { AppState } from 'react-native';

import { api } from '@/lib/api';
import type { AvailabilityCollection, City, ParkingLot, RegionCollection } from '@/lib/types';

export const REFRESH_SECONDS = 30;

export function useCityData() {
  const [city, setCity] = useState<City | null>(null);
  const [availability, setAvailability] = useState<AvailabilityCollection | null>(null);
  const [lots, setLots] = useState<ParkingLot[]>([]);
  const [regions, setRegions] = useState<RegionCollection['features']>([]);
  const [error, setError] = useState<string | null>(null);

  // Por enquanto há uma cidade (Ouro Branco); a API já suporta várias.
  useEffect(() => {
    (async () => {
      try {
        const cities = await api.cities();
        if (cities.length === 0) return setError('Nenhuma cidade cadastrada no servidor.');
        setCity(cities[0]);
        const [regionData, lotData] = await Promise.all([
          api.cityRegions(cities[0].id),
          api.cityParkingLots(cities[0].id),
        ]);
        setRegions(regionData.features);
        setLots(lotData);
      } catch (e) {
        setError((e as Error).message);
      }
    })();
  }, []);

  /** Busca a disponibilidade; o estado só muda depois da resposta (nunca de forma síncrona). */
  const fetchAvailability = useCallback(
    (onResult: (data: AvailabilityCollection | null, err: string | null) => void) => {
      if (!city) return;
      api
        .cityAvailability(city.id)
        .then((data) => onResult(data, null))
        .catch((e: Error) => onResult(null, e.message));
    },
    [city],
  );

  const refresh = useCallback(() => {
    fetchAvailability((data, err) => {
      if (data) setAvailability(data);
      setError(err);
    });
  }, [fetchAvailability]);

  // Atualiza a cada 30 s e sempre que o app volta ao primeiro plano.
  useEffect(() => {
    if (!city) return;
    let active = true;
    const load = () =>
      fetchAvailability((data, err) => {
        if (!active) return;
        if (data) setAvailability(data);
        setError(err);
      });
    load();
    const timer = setInterval(load, REFRESH_SECONDS * 1000);
    const sub = AppState.addEventListener('change', (state) => state === 'active' && load());
    return () => {
      active = false;
      clearInterval(timer);
      sub.remove();
    };
  }, [city, fetchAvailability]);

  const regionAvailability = useCallback(
    (regionId: number | null | undefined) =>
      regionId == null ? null : (availability?.features.find((f) => f.properties.region_id === regionId)?.properties ?? null),
    [availability],
  );

  return { city, regions, availability, lots, error, refresh, regionAvailability };
}
