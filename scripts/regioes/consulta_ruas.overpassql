// Executada em 2026-11-27 no espelho https://overpass.kumi.systems (base OSM 2026-06-01T08:52:28Z),
// pois o servidor principal estava sobrecarregado. Resultado: data/raw/osm_ouro_branco_ruas_2026-11-27.json
[out:json][timeout:180];
area["ISO3166-2"="BR-MG"]->.mg;
rel(area.mg)["name"="Ouro Branco"]["boundary"="administrative"]["admin_level"="8"];
map_to_area->.a;
way(area.a)["highway"~"^(primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified|residential|living_street|pedestrian)$"](-20.60,-43.77,-20.47,-43.60);
out tags geom;
