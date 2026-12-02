/**
 * Cliente HTTP da API do ParkFinder.
 *
 * Endereço da API: EXPO_PUBLIC_API_URL, se definido. Caso contrário, usa o IP do
 * computador que está servindo o app no Expo (o mesmo do QR code), na porta 8000.
 * Assim o celular encontra a API do docker compose sem configuração.
 */
import Constants from 'expo-constants';

import type {
  AvailabilityCollection,
  AvailabilityFeature,
  City,
  GeocodeResult,
  ParkingLot,
  PlaceKind,
  PrivacyPolicy,
  Progress,
  RecentDestination,
  RegionCollection,
  RegionOut,
  Report,
  ReportKind,
  SavedPlace,
  Trip,
  TripStart,
  User,
} from './types';

function resolveBaseUrl(): string {
  const fromEnv = process.env.EXPO_PUBLIC_API_URL;
  if (fromEnv) return fromEnv.replace(/\/$/, '');
  const hostUri = Constants.expoConfig?.hostUri; // ex.: "192.168.18.102:8081"
  const host = hostUri ? hostUri.split(':')[0] : 'localhost';
  return `http://${host}:8000/api/v1`;
}

export const API_URL = resolveBaseUrl();

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

let authToken: string | null = null;
let onUnauthorized: (() => void) | null = null;

export function setAuthToken(token: string | null) {
  authToken = token;
}

export function setUnauthorizedHandler(handler: (() => void) | null) {
  onUnauthorized = handler;
}

type Query = Record<string, string | number | boolean | undefined | null>;

async function request<T>(
  method: string,
  path: string,
  options: { query?: Query; json?: unknown; form?: Record<string, string> } = {},
): Promise<T> {
  // Query string montada à mão: o URL do React Native tem suporte limitado a searchParams.
  const params = Object.entries(options.query ?? {})
    .filter(([, v]) => v !== undefined && v !== null)
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`);
  const url = API_URL + path + (params.length ? `?${params.join('&')}` : '');
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (authToken) headers.Authorization = `Bearer ${authToken}`;

  let body: string | undefined;
  if (options.json !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(options.json);
  } else if (options.form) {
    headers['Content-Type'] = 'application/x-www-form-urlencoded';
    body = Object.entries(options.form)
      .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
      .join('&');
  }

  let response: Response;
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    response = await fetch(url, { method, headers, body, signal: controller.signal });
    clearTimeout(timer);
  } catch {
    throw new ApiError(0, `Sem conexão com o servidor (${API_URL}). Confira se o celular está na mesma rede Wi-Fi.`);
  }

  if (response.status === 401 && authToken && onUnauthorized) onUnauthorized();
  if (response.status === 204) return undefined as T;

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d: { msg?: string }) => d.msg).join('\n')
      : (detail ?? `Erro ${response.status}`);
    throw new ApiError(response.status, message);
  }
  return data as T;
}

export const api = {
  // Autenticação
  login: (email: string, password: string) =>
    request<{ access_token: string }>('POST', '/auth/login', { form: { username: email, password } }),
  register: (name: string, email: string, password: string) =>
    request<User>('POST', '/auth/register', { json: { name, email, password, accept_privacy: true } }),
  me: () => request<User>('GET', '/users/me'),
  progress: () => request<Progress>('GET', '/users/me/progress'),

  // Privacidade (LGPD)
  privacyPolicy: () => request<PrivacyPolicy>('GET', '/legal/privacy'),
  consent: (version: string) => request<User>('POST', '/users/me/consent', { json: { version } }),
  exportData: () => request<Record<string, unknown>>('GET', '/users/me/export'),
  deleteAccount: (password: string) => request<void>('DELETE', '/users/me', { json: { password } }),

  // Favoritos e destinos recentes
  places: () => request<SavedPlace[]>('GET', '/users/me/places'),
  savePlace: (place: { kind: PlaceKind; name?: string; label?: string; latitude: number; longitude: number }) =>
    request<SavedPlace>('POST', '/users/me/places', { json: place }),
  deletePlace: (id: number) => request<void>('DELETE', `/users/me/places/${id}`),
  recentDestinations: () => request<RecentDestination[]>('GET', '/users/me/recent-destinations'),
  clearHistory: () => request<{ trips_anonymized: number }>('DELETE', '/users/me/recent-destinations'),

  // Reportes ("Reportar algo")
  cityReports: (cityId: number) => request<Report[]>('GET', `/cities/${cityId}/reports`),
  createReport: (kind: ReportKind, latitude: number, longitude: number, note?: string) =>
    request<Report>('POST', '/reports', { json: { kind, latitude, longitude, note } }),
  voteReport: (id: number, stillThere: boolean) =>
    request<Report>('POST', `/reports/${id}/vote`, { json: { still_there: stillThere } }),
  closeReport: (id: number) => request<void>('DELETE', `/reports/${id}`),

  // Cidade, regiões e disponibilidade
  cities: () => request<City[]>('GET', '/cities'),
  /** Polígonos das regiões: baixados uma vez (a resposta é grande). */
  cityRegions: (cityId: number) => request<RegionCollection>('GET', `/cities/${cityId}/regions`),
  /** Níveis de disponibilidade sem os polígonos (resposta leve, usada na atualização periódica). */
  cityAvailability: (cityId: number) =>
    request<AvailabilityCollection>('GET', `/cities/${cityId}/availability`, { query: { geometry: false } }),
  locateRegion: (latitude: number, longitude: number) =>
    request<RegionOut>('GET', '/regions/locate', { query: { latitude, longitude } }),
  regionAvailability: (regionId: number) =>
    request<AvailabilityFeature>('GET', `/regions/${regionId}/availability`),

  // Estacionamentos
  cityParkingLots: (cityId: number) => request<ParkingLot[]>('GET', `/cities/${cityId}/parking-lots`),
  nearbyParkingLots: (latitude: number, longitude: number, radius_m = 800) =>
    request<ParkingLot[]>('GET', '/parking-lots/nearby', { query: { latitude, longitude, radius_m, limit: 5 } }),

  // Busca de destino
  geocodeSearch: (q: string, cityId?: number) =>
    request<GeocodeResult[]>('GET', '/geocode/search', { query: { q, city_id: cityId } }),
  geocodeReverse: (latitude: number, longitude: number) =>
    request<GeocodeResult>('GET', '/geocode/reverse', { query: { latitude, longitude } }),

  // Viagens
  startTrip: (latitude: number, longitude: number, label?: string) =>
    request<TripStart>('POST', '/trips', { json: { latitude, longitude, label } }),
  currentTrip: () => request<Trip | null>('GET', '/trips/current'),
  myTrips: () => request<Trip[]>('GET', '/trips/me', { query: { limit: 20 } }),
  arrive: (tripId: number) => request<Trip>('POST', `/trips/${tripId}/arrive`),
  feedback: (tripId: number, found_spot: boolean, gps?: { latitude: number; longitude: number; accuracy_m?: number }) =>
    request<Trip>('POST', `/trips/${tripId}/feedback`, { json: { found_spot, ...gps } }),
  cancelTrip: (tripId: number) => request<Trip>('POST', `/trips/${tripId}/cancel`),

  // Contribuição espontânea ("vagas aqui agora?")
  contribute: (latitude: number, longitude: number, found_spot: boolean, accuracy_m?: number) =>
    request('POST', '/parking-records', { json: { latitude, longitude, found_spot, accuracy_m } }),
};
