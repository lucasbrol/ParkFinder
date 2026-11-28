// Executada em 2026-11-27 em https://overpass-api.de (base OSM 2026-11-27T18:12:03Z).
// Resultado: data/raw/osm_ouro_branco_pois_2026-11-27.json
[out:json][timeout:120];
area["ISO3166-2"="BR-MG"]->.mg;
rel(area.mg)["name"="Ouro Branco"]["boundary"="administrative"]["admin_level"="8"];
map_to_area->.a;
(
  nwr(area.a)["amenity"~"^(school|college|university|kindergarten|restaurant|fast_food|cafe|bar|pub|ice_cream|bank|pharmacy|hospital|clinic|doctors|dentist|marketplace|townhall|courthouse|place_of_worship|post_office|fuel|library|theatre|cinema|bus_station|police|community_centre|social_facility)$"];
  nwr(area.a)["shop"];
  nwr(area.a)["leisure"~"^(park|playground|sports_centre|stadium|pitch|fitness_centre)$"];
  nwr(area.a)["place"="square"];
  nwr(area.a)["landuse"~"^(retail|commercial)$"];
  nwr(area.a)["office"];
  nwr(area.a)["tourism"~"^(hotel|guest_house|attraction|museum)$"];
);
out tags center;
