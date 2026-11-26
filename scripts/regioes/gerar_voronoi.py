"""Gera polígonos aproximados dos bairros de Ouro Branco-MG.

Contexto: nem a malha de bairros do IBGE (Censo 2022) nem a prefeitura
disponibilizam os limites dos bairros de Ouro Branco em formato vetorial.
O OpenStreetMap, porém, possui um ponto de referência (place=suburb /
neighbourhood) para cada bairro. A partir desses pontos, os polígonos são
aproximados por um diagrama de Voronoi: cada bairro recebe a área do plano
mais próxima do seu ponto do que de qualquer outro. Para evitar células
infinitas nas bordas, cada célula é recortada por um círculo de raio
RAIO_MAXIMO_M em torno do próprio ponto.

Uso:
    python scripts/regioes/gerar_voronoi.py \
        data/raw/osm_ouro_branco_bairros_2026-11-25.json \
        data/regioes/ouro_branco_bairros_voronoi.geojson

Dependência: shapely>=2.0 (inclui numpy)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import MultiPoint, Point, mapping
from shapely.ops import voronoi_diagram

RAIO_MAXIMO_M = 700.0

# Regiões do estudo de caso definidas no TCC I (nome no TCC -> nome no OSM).
REGIOES_ESTUDO_CASO = {
    "Centro": "Centro",
    "Pioneiros": "Pioneiros",
    "Primeiro de Maio": "Primeiro de Maio",
    "Siderurgia": "Siderurgia",
    "Luzia Augusta": "Luzia Augusta da Silva",
}

FONTE = (
    "OpenStreetMap contributors (ODbL), pontos place=suburb/neighbourhood "
    "obtidos via Overpass API em 2026-11-25"
)
METODO = f"Voronoi dos pontos OSM, recortado por raio de {RAIO_MAXIMO_M:.0f} m"


def carregar_pontos(caminho: Path) -> list[dict]:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    pontos = []
    for e in dados["elements"]:
        if e["type"] == "node" and "lat" in e:
            pontos.append(
                {"osm_id": e["id"], "nome": e["tags"]["name"],
                 "place": e["tags"].get("place"), "lat": e["lat"], "lon": e["lon"]}
            )
    return pontos


def main(entrada: Path, saida: Path) -> None:
    pontos = carregar_pontos(entrada)
    lat0 = sum(p["lat"] for p in pontos) / len(pontos)
    lon0 = sum(p["lon"] for p in pontos) / len(pontos)

    # Projeção equiretangular local (metros) — adequada para a escala de uma cidade.
    m_por_grau_lat = 111_320.0
    m_por_grau_lon = 111_320.0 * math.cos(math.radians(lat0))

    def para_metros(c: np.ndarray) -> np.ndarray:
        return np.column_stack(((c[:, 0] - lon0) * m_por_grau_lon, (c[:, 1] - lat0) * m_por_grau_lat))

    def para_graus(c: np.ndarray) -> np.ndarray:
        return np.column_stack((c[:, 0] / m_por_grau_lon + lon0, c[:, 1] / m_por_grau_lat + lat0))

    geradores = [shapely.transform(Point(p["lon"], p["lat"]), para_metros) for p in pontos]
    celulas = voronoi_diagram(MultiPoint(geradores), envelope=None)

    estudo = {v: k for k, v in REGIOES_ESTUDO_CASO.items()}
    features = []
    for p, g in zip(pontos, geradores):
        celula = next(c for c in celulas.geoms if c.contains(g))
        poligono = celula.intersection(g.buffer(RAIO_MAXIMO_M, quad_segs=32))
        poligono_wgs84 = shapely.transform(poligono, para_graus)
        features.append({
            "type": "Feature",
            "properties": {
                "nome": p["nome"],
                "nome_tcc": estudo.get(p["nome"]),
                "estudo_de_caso": p["nome"] in estudo,
                "osm_id": f"node/{p['osm_id']}",
                "place": p["place"],
                "area_km2": round(poligono.area / 1e6, 3),
                "fonte": FONTE,
                "metodo": METODO,
            },
            "geometry": mapping(poligono_wgs84),
        })

    features.sort(key=lambda f: (not f["properties"]["estudo_de_caso"], f["properties"]["nome"]))
    geojson = {"type": "FeatureCollection", "name": "ouro_branco_bairros_voronoi",
               "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::4326"}},
               "features": features}
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(geojson, ensure_ascii=False, indent=1), encoding="utf-8")

    faltando = set(REGIOES_ESTUDO_CASO.values()) - {p["nome"] for p in pontos}
    print(f"{len(features)} bairros gravados em {saida}")
    print("Regiões do estudo de caso ausentes no OSM:", faltando or "nenhuma")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
