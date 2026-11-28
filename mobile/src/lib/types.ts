/** Tipos das respostas da API do ParkFinder (backend/app/schemas). */

export type AvailabilityLevel = 'high' | 'medium' | 'low' | 'insufficient';

export interface User {
  id: number;
  name: string;
  email: string;
  role: 'user' | 'admin';
  is_active: boolean;
  created_at: string;
}

export interface City {
  id: number;
  name: string;
  state: string;
  country: string;
  latitude: number;
  longitude: number;
}

export type Position = [number, number]; // [longitude, latitude] (GeoJSON)

export interface MultiPolygonGeometry {
  type: 'MultiPolygon' | 'Polygon';
  coordinates: Position[][][] | Position[][];
}

export interface AvailabilityProperties {
  region_id: number;
  region_name: string;
  level: AvailabilityLevel;
  availability_index: number | null;
  found_count: number;
  not_found_count: number;
  total: number;
}

export interface AvailabilityFeature {
  type: 'Feature';
  geometry: MultiPolygonGeometry | null;
  properties: AvailabilityProperties;
}

export interface AvailabilityCollection {
  type: 'FeatureCollection';
  city_id: number;
  evaluated_at: string;
  window_minutes: number;
  min_contributions: number;
  features: AvailabilityFeature[];
}

export interface RegionOut {
  id: number;
  city_id: number;
  name: string;
  source: string | null;
}

export interface RegionCollection {
  type: 'FeatureCollection';
  features: { type: 'Feature'; geometry: MultiPolygonGeometry; properties: RegionOut }[];
}

export interface ParkingLot {
  id: number;
  city_id: number;
  name: string | null;
  latitude: number;
  longitude: number;
  fee: boolean | null;
  price_info: string | null;
  capacity: number | null;
  access: string | null;
  kind: string | null;
  opening_hours: string | null;
  source: string;
  distance_m: number | null;
}

export interface GeocodeResult {
  label: string;
  full_label: string | null;
  latitude: number;
  longitude: number;
}

export type TripStatus = 'active' | 'arrived' | 'completed' | 'cancelled';

export interface Trip {
  id: number;
  status: TripStatus;
  destination_latitude: number;
  destination_longitude: number;
  destination_label: string | null;
  region_id: number | null;
  region_name: string | null;
  shown_level: AvailabilityLevel | null;
  shown_index: number | null;
  shown_total: number | null;
  started_at: string;
  arrived_at: string | null;
  feedback_at: string | null;
  feedback_deadline: string;
  found_spot: boolean | null;
  record_id: number | null;
}

export interface TripStart extends Trip {
  availability: AvailabilityFeature | null;
  nearby_parking_lots: ParkingLot[];
}

export interface Badge {
  code: string;
  title: string;
  description: string;
  achieved: boolean;
  current: number;
  target: number;
}

export interface Progress {
  points: number;
  level: string;
  level_floor: number;
  next_level: string | null;
  next_level_points: number | null;
  contributions: number;
  trip_feedbacks: number;
  streak_days: number;
  helped_drivers: number;
  helped_drivers_today: number;
  badges: Badge[];
}

export interface Destination {
  latitude: number;
  longitude: number;
  label: string;
}
