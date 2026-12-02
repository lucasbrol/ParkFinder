/**
 * Cidade atual, polígonos das regiões (baixados uma vez), níveis de disponibilidade e
 * reportes ativos (atualizados a cada 30 s, sem geometria) e estacionamentos.
 */
import { useCallback, useEffect, useState } from 'react';
import { AppState } from 'react-native';

import { api } from '@/lib/api';
import type { AvailabilityCollection, City, ParkingLot, RegionCollection, Report } from '@/lib/types';

export const REFRESH_SECONDS = 30;

export function useCityData() {
  const [city, setCity] = useState<City | null>(null);
  const [availability, setAvailability] = useState<AvailabilityCollection | null>(null);
  const [reports, setReports] = useState<Report[]>([]);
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

  /** Busca disponibilidade e reportes; o estado só muda depois da resposta (nunca de forma síncrona). */
  const fetchLive = useCallback(
    (onResult: (data: AvailabilityCollection | null, reps: Report[] | null, err: string | null) => void) => {
      if (!city) return;
      Promise.all([api.cityAvailability(city.id), api.cityReports(city.id).catch(() => null)])
        .then(([data, reps]) => onResult(data, reps, null))
        .catch((e: Error) => onResult(null, null, e.message));
    },
    [city],
  );

  const apply = useCallback((data: AvailabilityCollection | null, reps: Report[] | null, err: string | null) => {
    if (data) setAvailability(data);
    if (reps) setReports(reps);
    setError(err);
  }, []);

  const refresh = useCallback(() => fetchLive(apply), [fetchLive, apply]);

  // Atualiza a cada 30 s e sempre que o app volta ao primeiro plano.
  useEffect(() => {
    if (!city) return;
    let active = true;
    const load = () => fetchLive((d, r, e) => active && apply(d, r, e));
    load();
    const timer = setInterval(load, REFRESH_SECONDS * 1000);
    const sub = AppState.addEventListener('change', (state) => state === 'active' && load());
    return () => {
      active = false;
      clearInterval(timer);
      sub.remove();
    };
  }, [city, fetchLive, apply]);

  const regionAvailability = useCallback(
    (regionId: number | null | undefined) =>
      regionId == null ? null : (availability?.features.find((f) => f.properties.region_id === regionId)?.properties ?? null),
    [availability],
  );

  /** Atualiza um reporte na lista local (após votar) ou remove (null). */
  const updateReport = useCallback((id: number, updated: Report | null) => {
    setReports((cur) => (updated ? cur.map((r) => (r.id === id ? updated : r)) : cur.filter((r) => r.id !== id)));
  }, []);

  return { city, regions, availability, reports, lots, error, refresh, regionAvailability, updateReport };
}
