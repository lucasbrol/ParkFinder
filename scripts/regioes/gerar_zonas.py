"""Gera as zonas de Ouro Branco-MG para a classificação de disponibilidade (cidade inteira).

Ideia: dentro do mesmo bairro, a facilidade de estacionar muda muito perto de
escolas, comércio, praças, igrejas e serviços. Por isso a cidade é dividida em:

1. **Mancha urbana**: a área ocupada pelas ruas locais (OSM `highway=*`; vias
   `unclassified` só se pavimentadas, pois em geral são estradas rurais), com um
   buffer de 45 m e um fechamento morfológico (+80 m / -80 m) para preencher os quarteirões.
2. **Zonas de bairro**: células de Voronoi dos 30 pontos de bairro do OSM, recortadas
   pela mancha urbana. Elas cobrem a cidade inteira.
3. **Polos de atração**: pontos de interesse com peso de atração de veículos
   (escolas 3; comércio e serviços 2; igrejas, praças e parques 1) são agrupados
   por densidade (DBSCAN com pesos: raio de 170 m, peso mínimo 3). Cada grupo vira
   uma zona (buffer de 110 m em torno dos pontos), recortada pela mancha urbana.
   Uma escola isolada já forma um polo; um comércio isolado, não. Polos maiores
   que 15 ha (o miolo da cidade encadeia muitos pontos) são divididos por k-means
   nos seus pontos de interesse, e a área é repartida por Voronoi entre os subgrupos.
4. **Zonas finais**: os polos + o restante de cada bairro. Fragmentos menores que
   1,5 ha são incorporados à zona vizinha com maior fronteira em comum. A simplificação
   final é conjunta (coverage simplify), então zonas vizinhas não se sobrepõem.

Pontos levantados em campo podem ser acrescentados em um CSV (`--extra`) com as
colunas `nome,categoria,latitude,longitude` (categoria: escola, comercio, servico,
praca, igreja), sem alterar o código.

Uso (a partir da raiz do repositório):
    python scripts/regioes/gerar_zonas.py \
        --bairros data/raw/osm_ouro_branco_bairros_2026-11-25.json \
        --pois data/raw/osm_ouro_branco_pois_2026-11-27.json \
        --ruas data/raw/osm_ouro_branco_ruas_2026-11-27.json \
        --saida data/regioes/ouro_branco_zonas.geojson

Dependência: shapely>=2.0 (inclui numpy).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPoint, Point, mapping
from shapely.ops import unary_union, voronoi_diagram

# ---------------- Parâmetros (documentados no FONTES.md) ----------------
RUA_BUFFER_M = 45
FECHAMENTO_M = 80
AREA_MIN_COMPONENTE_M2 = 300_000
DIST_BAIRRO_COMPONENTE_M = 400
MARGEM_CIDADE_M = 1_500
DBSCAN_RAIO_M = 170
DBSCAN_PESO_MIN = 3
POLO_BUFFER_M = 110
POLO_AREA_MAX_M2 = 150_000
FRAGMENTO_MIN_M2 = 15_000
SIMPLIFICACAO_M = 4

RUAS_LOCAIS = {"residential", "living_street", "tertiary", "tertiary_link", "pedestrian"}
# "unclassified" no OSM local costuma ser estrada rural de terra: só entra se pavimentada.
PAVIMENTO = {"paved", "asphalt", "concrete", "paving_stones", "sett"}

FONTE = "OpenStreetMap contributors (ODbL), via Overpass API, nov. 2026"
METODO = "Zonas ParkFinder: Voronoi de bairros + polos DBSCAN de POIs, recortados pela mancha urbana"


@dataclass
class Poi:
    nome: str | None
    categoria: str  # escola, comercio, servico, praca, igreja
    peso: int
    x: float
    y: float
    origem: str = "osm"


@dataclass
class Zona:
    nome: str
    tipo: str  # "bairro" ou "polo"
    bairro: str
    geom: shapely.Geometry
    pois: list[Poi] = field(default_factory=list)


def categoria_e_peso(tags: dict) -> tuple[str, int] | None:
    a, shop, leisure = tags.get("amenity"), tags.get("shop"), tags.get("leisure")
    if a in {"school", "college", "university", "kindergarten"}:
        return "escola", 3
    if shop or a in {"restaurant", "fast_food", "cafe", "bar", "pub", "ice_cream", "marketplace"} \
            or tags.get("landuse") in {"retail", "commercial"}:
        return "comercio", 2
    if a in {"bank", "pharmacy", "hospital", "clinic", "doctors", "dentist", "townhall", "courthouse",
             "post_office", "library", "theatre", "cinema", "bus_station", "community_centre",
             "social_facility", "police"} or tags.get("office") or tags.get("tourism") in {"hotel", "guest_house"}:
        return "servico", 2
    if a == "place_of_worship":
        return "igreja", 1
    if tags.get("place") == "square" or leisure in {"park", "stadium", "sports_centre"} \
            or tags.get("tourism") in {"attraction", "museum"}:
        return "praca", 1
    return None  # quadras (pitch), postos, playgrounds isolados: pouco efeito na demanda de vagas


PESO_EXTRA = {"escola": 3, "comercio": 2, "servico": 2, "igreja": 1, "praca": 1}
ROTULO = {"escola": "Escola", "comercio": "Comércio", "servico": "Serviços", "igreja": "Igreja", "praca": "Praça"}


class Projecao:
    """Equiretangular local em metros (suficiente para a escala da cidade)."""

    def __init__(self, lat0: float, lon0: float) -> None:
        self.lat0, self.lon0 = lat0, lon0
        self.mx = 111_320.0 * math.cos(math.radians(lat0))
        self.my = 111_320.0

    def xy(self, lat: float, lon: float) -> tuple[float, float]:
        return (lon - self.lon0) * self.mx, (lat - self.lat0) * self.my

    def para_graus(self, geom):
        def f(c: np.ndarray) -> np.ndarray:
            return np.column_stack((c[:, 0] / self.mx + self.lon0, c[:, 1] / self.my + self.lat0))
        return shapely.transform(geom, f)


def coord(e: dict) -> tuple[float, float] | None:
    if "lat" in e:
        return e["lat"], e["lon"]
    if "center" in e:
        return e["center"]["lat"], e["center"]["lon"]
    return None


def dbscan_pesos(pois: list[Poi], raio: float, peso_min: int) -> list[list[Poi]]:
    """DBSCAN (ESTER et al., 1996) em que a densidade é a soma dos pesos no raio."""
    pts = np.array([[p.x, p.y] for p in pois])
    pesos = np.array([p.peso for p in pois])
    dist = np.sqrt(((pts[:, None, :] - pts[None, :, :]) ** 2).sum(-1))
    vizinhos = [np.flatnonzero(dist[i] <= raio) for i in range(len(pois))]
    nucleo = [pesos[v].sum() >= peso_min for v in vizinhos]
    rotulo = [-1] * len(pois)
    grupo = 0
    for i in range(len(pois)):
        if rotulo[i] != -1 or not nucleo[i]:
            continue
        rotulo[i] = grupo
        fila = list(vizinhos[i])
        while fila:
            j = fila.pop()
            if rotulo[j] == -1:
                rotulo[j] = grupo
                if nucleo[j]:
                    fila.extend(vizinhos[j])
        grupo += 1
    return [[p for p, r in zip(pois, rotulo) if r == g] for g in range(grupo)]


def kmeans(pts: np.ndarray, k: int, iteracoes: int = 50) -> np.ndarray:
    """k-means determinístico (início pelos pontos mais afastados entre si)."""
    centros = [pts[0]]
    for _ in range(1, k):
        d = np.min([((pts - c) ** 2).sum(1) for c in centros], axis=0)
        centros.append(pts[int(d.argmax())])
    c = np.array(centros, dtype=float)
    for _ in range(iteracoes):
        rot = ((pts[:, None, :] - c[None]) ** 2).sum(-1).argmin(1)
        novo = np.array([pts[rot == j].mean(0) if (rot == j).any() else c[j] for j in range(k)])
        if np.allclose(novo, c):
            break
        c = novo
    return rot


def dividir_polo(geom, membros: list[Poi]) -> list[tuple[shapely.Geometry, list[Poi]]]:
    """Divide um polo grande em partes de ~POLO_AREA_MAX_M2 (k-means + Voronoi dos centróides)."""
    k = min(len(membros), math.ceil(geom.area / POLO_AREA_MAX_M2))
    if k <= 1:
        return [(geom, membros)]
    pts = np.array([[p.x, p.y] for p in membros])
    rot = kmeans(pts, k)
    grupos = [[p for p, r in zip(membros, rot) if r == j] for j in range(k)]
    grupos = [g for g in grupos if g]
    centros = [Point(np.mean([p.x for p in g]), np.mean([p.y for p in g])) for g in grupos]
    cel = voronoi_diagram(MultiPoint(centros), envelope=geom.buffer(1_000))
    partes = []
    for g, c in zip(grupos, centros):
        celula = next(v for v in cel.geoms if v.contains(c))
        parte = celula.intersection(geom)
        if not parte.is_empty:
            partes.append((parte, g))
    return partes


def nome_polo(pois: list[Poi]) -> str:
    """Nome do ponto de maior peso que tenha nome; senão, a categoria dominante."""
    cats = Counter(p.categoria for p in pois)
    nomeados = [p for p in pois if p.nome]
    if nomeados:
        return max(nomeados, key=lambda p: p.peso).nome[:60]
    dom = max(cats, key=lambda c: (cats[c] * PESO_EXTRA[c]))
    return ROTULO[dom] + ("s" if cats[dom] > 1 and dom != "comercio" else "")


def gerar(args: argparse.Namespace) -> list[Zona]:
    bairros_raw = json.loads(Path(args.bairros).read_text(encoding="utf-8"))["elements"]
    bairros = [(e["tags"]["name"], e["lat"], e["lon"]) for e in bairros_raw if e["type"] == "node"]
    lat0 = sum(b[1] for b in bairros) / len(bairros)
    lon0 = sum(b[2] for b in bairros) / len(bairros)
    proj = Projecao(lat0, lon0)
    pontos_bairro = [Point(proj.xy(lat, lon)) for _, lat, lon in bairros]

    # 1. Mancha urbana a partir das ruas locais.
    ruas = []
    for e in json.loads(Path(args.ruas).read_text(encoding="utf-8"))["elements"]:
        tags = e.get("tags", {})
        urbana = tags.get("highway") in RUAS_LOCAIS or (
            tags.get("highway") == "unclassified" and tags.get("surface") in PAVIMENTO
        )
        if urbana and len(e.get("geometry", [])) >= 2:
            ruas.append(LineString([proj.xy(g["lat"], g["lon"]) for g in e["geometry"]]))
    mancha = unary_union([r.buffer(RUA_BUFFER_M, quad_segs=4) for r in ruas])
    mancha = mancha.buffer(FECHAMENTO_M, quad_segs=4).buffer(-FECHAMENTO_M, quad_segs=4)
    limite = MultiPoint(pontos_bairro).convex_hull.buffer(MARGEM_CIDADE_M)
    componentes = [g for g in getattr(mancha, "geoms", [mancha])]
    perto = unary_union([p.buffer(DIST_BAIRRO_COMPONENTE_M) for p in pontos_bairro])
    mancha = unary_union([
        c for c in componentes if c.area >= AREA_MIN_COMPONENTE_M2 or c.intersects(perto)
    ]).intersection(limite)

    # 2. Zonas de bairro (Voronoi) recortadas pela mancha.
    celulas = voronoi_diagram(MultiPoint(pontos_bairro), envelope=limite.buffer(5_000))
    zonas_bairro: dict[str, shapely.Geometry] = {}
    for (nome, _, _), p in zip(bairros, pontos_bairro):
        cel = next(c for c in celulas.geoms if c.contains(p))
        zonas_bairro[nome] = cel.intersection(mancha)

    def bairro_de(geom) -> str:
        c = geom.representative_point()
        return min(zip(bairros, pontos_bairro), key=lambda bp: bp[1].distance(c))[0][0]

    # 3. Polos de atração.
    pois: list[Poi] = []
    for e in json.loads(Path(args.pois).read_text(encoding="utf-8"))["elements"]:
        cw, c = categoria_e_peso(e.get("tags", {})), coord(e)
        if cw and c:
            x, y = proj.xy(*c)
            pois.append(Poi(e["tags"].get("name"), cw[0], cw[1], x, y))
    if args.extra:
        with open(args.extra, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                x, y = proj.xy(float(row["latitude"]), float(row["longitude"]))
                cat = row["categoria"].strip().lower()
                pois.append(Poi(row["nome"] or None, cat, PESO_EXTRA[cat], x, y, origem="levantamento"))
    pois = [p for p in pois if mancha.buffer(POLO_BUFFER_M).contains(Point(p.x, p.y))]

    grupos = dbscan_pesos(pois, DBSCAN_RAIO_M, DBSCAN_PESO_MIN)
    areas = [
        unary_union([Point(p.x, p.y).buffer(POLO_BUFFER_M, quad_segs=8) for p in g])
        .buffer(40).buffer(-40).intersection(mancha)
        for g in grupos
    ]
    # Polos que se sobrepõem viram um só.
    uniao = unary_union(areas)
    polos: list[Zona] = []
    for comp in getattr(uniao, "geoms", [uniao]):
        if comp.is_empty or comp.area < FRAGMENTO_MIN_M2:
            continue
        membros = [p for g, a in zip(grupos, areas) if a.intersects(comp) for p in g]
        for parte, ps in dividir_polo(comp, membros):
            polos.append(Zona(nome="", tipo="polo", bairro=bairro_de(parte), geom=parte, pois=ps))

    # 4. Restante de cada bairro.
    todos_polos = unary_union([z.geom for z in polos])
    zonas: list[Zona] = list(polos)
    for nome, geom in zonas_bairro.items():
        resto = geom.difference(todos_polos)
        if not resto.is_empty:
            zonas.append(Zona(nome=nome, tipo="bairro", bairro=nome, geom=resto))

    # Fragmentos pequenos são incorporados ao vizinho de maior fronteira.
    pecas: list[Zona] = []
    for z in zonas:
        for g in getattr(z.geom, "geoms", [z.geom]):
            if g.area > 1:
                pecas.append(Zona(z.nome, z.tipo, z.bairro, g, z.pois))
    grandes = [p for p in pecas if p.geom.area >= FRAGMENTO_MIN_M2]
    for peq in (p for p in pecas if p.geom.area < FRAGMENTO_MIN_M2):
        viz = max(grandes, key=lambda g: g.geom.buffer(1).intersection(peq.geom.buffer(1)).area, default=None)
        if viz is not None and viz.geom.buffer(1).intersects(peq.geom):
            viz.geom = unary_union([viz.geom, peq.geom])
    # Reagrupa as partes que pertencem à mesma zona.
    finais: dict[tuple[str, str, int], Zona] = {}
    for p in grandes:
        chave = (p.tipo, p.bairro, id(p.pois) if p.tipo == "polo" else 0)
        if chave in finais:
            finais[chave].geom = unary_union([finais[chave].geom, p.geom])
        else:
            finais[chave] = Zona(p.nome, p.tipo, p.bairro, p.geom, p.pois)

    # Nomes únicos.
    resultado = sorted(finais.values(), key=lambda z: (z.bairro, z.tipo != "bairro", -z.geom.area))
    usados: Counter = Counter()
    for z in resultado:
        base = z.bairro if z.tipo == "bairro" else f"{z.bairro} · {nome_polo(z.pois)}"
        usados[base] += 1
        z.nome = base if usados[base] == 1 else f"{base} ({usados[base]})"
    # Simplificação conjunta (preserva as bordas compartilhadas: sem sobreposições nem frestas).
    simplificadas = shapely.coverage_simplify(np.array([z.geom for z in resultado], dtype=object), SIMPLIFICACAO_M)
    for z, g in zip(resultado, simplificadas):
        z.geom = shapely.make_valid(g)
    sobrepostas = [
        (a.nome, b.nome) for i, a in enumerate(resultado) for b in resultado[i + 1:]
        if a.geom.intersection(b.geom).area > 1.0
    ]
    if sobrepostas:
        raise SystemExit(f"zonas sobrepostas: {sobrepostas[:5]}")
    salvar(resultado, proj, Path(args.saida))
    return resultado


def valida_em_graus(geom):
    """A conversão metros -> graus pode deixar vértices quase encostados inválidos (arredondamento)."""
    if geom.is_valid:
        return geom
    partes = [g for g in shapely.get_parts(shapely.make_valid(geom)) if g.geom_type == "Polygon" and g.area > 0]
    corrigida = shapely.MultiPolygon(partes) if len(partes) > 1 else partes[0]
    assert corrigida.is_valid
    return corrigida


def salvar(zonas: list[Zona], proj: Projecao, saida: Path) -> None:
    features = []
    for z in zonas:
        cats = Counter(p.categoria for p in z.pois)
        features.append({
            "type": "Feature",
            "properties": {
                "nome": z.nome,
                "tipo": z.tipo,
                "bairro": z.bairro,
                "area_km2": round(z.geom.area / 1e6, 3),
                "pois": sorted({p.nome for p in z.pois if p.nome}),
                "categorias": dict(cats),
                "fonte": FONTE,
                "metodo": METODO,
            },
            "geometry": mapping(valida_em_graus(proj.para_graus(z.geom))),
        })
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({"type": "FeatureCollection", "name": saida.stem, "features": features},
                                ensure_ascii=False), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bairros", required=True)
    ap.add_argument("--pois", required=True)
    ap.add_argument("--ruas", required=True)
    ap.add_argument("--extra", help="CSV opcional de pontos levantados em campo")
    ap.add_argument("--saida", required=True)
    zonas = gerar(ap.parse_args())
    polos = [z for z in zonas if z.tipo == "polo"]
    print(f"{len(zonas)} zonas: {len(zonas) - len(polos)} de bairro + {len(polos)} polos de atração")
    print(f"Área urbana coberta: {sum(z.geom.area for z in zonas) / 1e6:.2f} km²")


if __name__ == "__main__":
    main()
