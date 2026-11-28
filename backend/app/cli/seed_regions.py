"""Carrega uma cidade e suas regiões a partir de um GeoJSON.

Demonstra o critério "multicidade sem alterar código": incluir uma nova
cidade exige apenas um arquivo de geometrias e este comando.

Exemplo (Ouro Branco, só as 5 regiões do estudo de caso):
    python -m app.cli.seed_regions ../data/regioes/ouro_branco_bairros_voronoi.geojson \
        --city "Ouro Branco" --state MG

Propriedades lidas de cada feature: `nome_tcc` ou `nome` ou `name` (nome da
região), `estudo_de_caso` (filtro padrão), `fonte` e `metodo` (procedência).
"""
import argparse
import asyncio
import json
from pathlib import Path

from shapely.geometry import shape

from app.db.session import SessionLocal, engine
from app.repositories.city_repository import CityRepository
from app.repositories.region_repository import RegionRepository


def _region_name(props: dict) -> str:
    for key in ("nome_tcc", "nome", "name"):
        if props.get(key):
            return str(props[key])
    raise ValueError(f"feature sem nome: {props}")


def _source(props: dict) -> str | None:
    parts = [props.get("metodo"), props.get("fonte")]
    text = " | ".join(p for p in parts if p)
    return text[:255] or None


async def seed(args: argparse.Namespace) -> None:
    data = json.loads(Path(args.geojson).read_text(encoding="utf-8"))
    features = data["features"]
    if not args.all:
        features = [f for f in features if f["properties"].get("estudo_de_caso", True)]
    if not features:
        raise SystemExit("nenhuma feature selecionada no arquivo")

    if args.latitude is None or args.longitude is None:
        centroid = shape(
            {"type": "GeometryCollection", "geometries": [f["geometry"] for f in features]}
        ).centroid
        args.latitude, args.longitude = centroid.y, centroid.x

    async with SessionLocal() as session:
        cities = CityRepository(session)
        city = await cities.get_by_name(args.city, args.state, args.country)
        if city is None:
            city = await cities.create(
                name=args.city, state=args.state, country=args.country,
                latitude=args.latitude, longitude=args.longitude,
            )
            print(f"Cidade criada: {city.name}/{city.state} (id={city.id})")
        else:
            print(f"Cidade já existente: {city.name}/{city.state} (id={city.id})")

        regions = RegionRepository(session)
        existing = {r.name: r for r, _ in await regions.list_with_geojson(city_id=city.id)}
        if args.prune:
            # Remove as regiões que não estão no arquivo. Contribuições e viagens
            # ligadas a elas ficam sem região (FK com ON DELETE SET NULL).
            names_in_file = {_region_name(f["properties"]) for f in features}
            for name, region in list(existing.items()):
                if name not in names_in_file:
                    await regions.delete(region)
                    del existing[name]
                    print(f"  - {name} (removida)")
            await session.flush()
        for feature in features:
            name = _region_name(feature["properties"])
            if name in existing:
                if not args.replace:
                    print(f"  = {name} (já existe, mantida)")
                    continue
                await regions.delete(existing[name])
                await session.flush()
            await regions.create(
                city_id=city.id, name=name, geometry=feature["geometry"],
                source=_source(feature["properties"]),
            )
            print(f"  + {name}")
        await session.commit()
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("geojson", help="arquivo GeoJSON (FeatureCollection de Polygon/MultiPolygon)")
    parser.add_argument("--city", required=True)
    parser.add_argument("--state", required=True, help="sigla da UF, ex.: MG")
    parser.add_argument("--country", default="Brasil")
    parser.add_argument("--latitude", type=float, help="centro do mapa (padrão: centroide das regiões)")
    parser.add_argument("--longitude", type=float)
    parser.add_argument("--all", action="store_true", help="carrega todas as features, não só o estudo de caso")
    parser.add_argument("--replace", action="store_true", help="substitui regiões já existentes com o mesmo nome")
    parser.add_argument("--prune", action="store_true", help="remove regiões da cidade que não estão no arquivo")
    asyncio.run(seed(parser.parse_args()))


if __name__ == "__main__":
    main()
