// Consulta Overpass API (https://overpass-api.de/api/interpreter)
// Executada em 2026-11-25 (base OSM: 2026-11-25T21:12:36Z).
// Resultado salvo em data/raw/osm_ouro_branco_bairros_2026-11-25.json
[out:json][timeout:90];
area["ISO3166-2"="BR-MG"]->.mg;
rel(area.mg)["name"="Ouro Branco"]["boundary"="administrative"]["admin_level"="8"];
map_to_area->.a;
(
  node(area.a)["place"~"suburb|neighbourhood|quarter"];
  rel(area.a)["boundary"="administrative"]["admin_level"="10"];
);
out tags geom;
rel(area.mg)["name"="Ouro Branco"]["boundary"="administrative"]["admin_level"="8"];
out tags;
