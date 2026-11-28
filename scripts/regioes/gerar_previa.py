"""Gera docs/previa_regioes.html: mapa Leaflet para conferir os polígonos gerados.

Uso: python scripts/regioes/gerar_previa.py data/regioes/ouro_branco_bairros_voronoi.geojson docs/previa_regioes.html
"""
import json
import sys
from pathlib import Path

HTML = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Prévia das regiões</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body,#map{height:100%;margin:0;font-family:system-ui,sans-serif}
.legenda{background:#fff;padding:8px 10px;border-radius:6px;box-shadow:0 1px 4px #0003;font-size:13px;line-height:1.5}
.legenda i{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;border:1px solid #333}
.rotulo{background:transparent;border:0;box-shadow:none;font-size:11px;font-weight:600;color:#222;text-shadow:0 0 3px #fff,0 0 3px #fff}</style>
</head><body><div id="map"></div><script>
const dados = __GEOJSON__;
const map = L.map('map'); window.lmap = map;
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '&copy; OpenStreetMap contributors', maxZoom: 19 }).addTo(map);
const camada = L.geoJSON(dados, {
  style: f => (f.properties.tipo === 'polo' || f.properties.estudo_de_caso)
    ? {color:'#c2410c', weight:2, fillColor:'#f97316', fillOpacity:0.4}
    : {color:'#1d4ed8', weight:1, fillColor:'#60a5fa', fillOpacity:0.15},
  onEachFeature: (f, l) => {
    const p = f.properties;
    l.bindTooltip(p.nome, {permanent: p.tipo === 'bairro' || p.estudo_de_caso === true, direction:'center', className:'rotulo'});
    l.bindPopup(`<b>${p.nome}</b><br>Área: ${p.area_km2} km²${p.pois && p.pois.length ? '<br>Pontos: ' + p.pois.join(', ') : ''}<br><small>${p.metodo}</small>`);
  }}).addTo(map);
map.fitBounds(camada.getBounds());
const leg = L.control({position:'bottomleft'});
leg.onAdd = () => { const d = L.DomUtil.create('div','legenda');
  d.innerHTML = '<i style="background:#f97316"></i>Polos de atração (escolas, comércio, praças)<br><i style="background:#93c5fd"></i>Zonas de bairro';
  return d; };
leg.addTo(map);
</script></body></html>
"""

geojson = Path(sys.argv[1]).read_text(encoding="utf-8")
Path(sys.argv[2]).write_text(HTML.replace("__GEOJSON__", geojson), encoding="utf-8")
print("Prévia gravada em", sys.argv[2])
