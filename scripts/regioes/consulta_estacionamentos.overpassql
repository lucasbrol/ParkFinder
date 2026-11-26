// Consulta Overpass API (https://overpass-api.de/api/interpreter)
// Executada em 2026-11-26 (base OSM: 2026-11-26T00:21:13Z).
// Resultado salvo em data/raw/osm_ouro_branco_estacionamentos_2026-11-26.json
[out:json][timeout:90];
area["ISO3166-2"="BR-MG"]->.mg;
rel(area.mg)["name"="Ouro Branco"]["boundary"="administrative"]["admin_level"="8"];
map_to_area->.a;
(
  nwr(area.a)["amenity"="parking"];
  nwr(area.a)["amenity"="parking_space"];
  way(area.a)["parking:lane:both"];
  way(area.a)["parking:both"];
  way(area.a)["parking:left"];
  way(area.a)["parking:right"];
);
out tags center;
