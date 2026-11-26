import type { LatLng } from 'react-native-maps';

import type { MultiPolygonGeometry, Position } from './types';

/** Distância de haversine em metros. */
export function distanceMeters(a: LatLng, b: LatLng): number {
  const r = 6371000;
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(b.latitude - a.latitude);
  const dLon = toRad(b.longitude - a.longitude);
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(toRad(a.latitude)) * Math.cos(toRad(b.latitude)) * Math.sin(dLon / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(h));
}

export function formatDistance(meters: number): string {
  return meters < 1000 ? `${Math.round(meters / 10) * 10} m` : `${(meters / 1000).toFixed(1).replace('.', ',')} km`;
}

const toLatLng = (ring: Position[]): LatLng[] => ring.map(([longitude, latitude]) => ({ latitude, longitude }));

/** Converte Polygon/MultiPolygon GeoJSON em anéis para o <Polygon> do mapa. */
export function polygonsFromGeometry(geometry: MultiPolygonGeometry): { outer: LatLng[]; holes: LatLng[][] }[] {
  const polygons = (
    geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates
  ) as Position[][][];
  return polygons.map(([outer, ...holes]) => ({ outer: toLatLng(outer), holes: holes.map(toLatLng) }));
}
