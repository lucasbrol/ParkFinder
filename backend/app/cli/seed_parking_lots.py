"""Importa estacionamentos de uma resposta da Overpass API (OpenStreetMap).

    python -m app.cli.seed_parking_lots ../data/raw/osm_ouro_branco_estacionamentos_2026-11-26.json \
        --city "Ouro Branco" --state MG

Idempotente: elementos já importados (mesmo osm_id) são atualizados, não duplicados.
Só importa `amenity=parking`; vagas avulsas e trechos de rua são ignorados.
"""
import argparse
import asyncio
import json
from pathlib import Path

from app.db.session import SessionLocal, engine
from app.repositories.city_repository import CityRepository
from app.repositories.parking_lot_repository import ParkingLotRepository

FEE = {"yes": True, "no": False}


def _capacity(value: str | None) -> int | None:
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def parse(elements: list[dict]) -> list[dict]:
    lots = []
    for e in elements:
        tags = e.get("tags", {})
        if tags.get("amenity") != "parking":
            continue
        lat = e.get("lat", e.get("center", {}).get("lat"))
        lon = e.get("lon", e.get("center", {}).get("lon"))
        if lat is None or lon is None:
            continue
        lots.append({
            "osm_id": f"{e['type']}/{e['id']}",
            "latitude": lat,
            "longitude": lon,
            "name": tags.get("name"),
            "fee": FEE.get(tags.get("fee", "")),
            "price_info": tags.get("charge"),
            "capacity": _capacity(tags.get("capacity")),
            "access": tags.get("access"),
            "kind": tags.get("parking"),
            "opening_hours": tags.get("opening_hours"),
            "source": "osm",
        })
    return lots


async def seed(args: argparse.Namespace) -> None:
    data = json.loads(Path(args.overpass_json).read_text(encoding="utf-8"))
    lots = parse(data["elements"])
    async with SessionLocal() as session:
        city = await CityRepository(session).get_by_name(args.city, args.state, args.country)
        if city is None:
            raise SystemExit("cidade não cadastrada: rode antes o seed_regions")
        repo = ParkingLotRepository(session)
        created = updated = 0
        for lot in lots:
            lot_id = await repo.get_id_by_osm(lot["osm_id"])
            if lot_id is None:
                await repo.create(city_id=city.id, **lot)
                created += 1
            else:
                await repo.update(lot_id, **{k: v for k, v in lot.items() if k != "osm_id"})
                updated += 1
        await session.commit()
    await engine.dispose()
    print(f"{created} estacionamentos criados, {updated} atualizados ({city.name}/{city.state}).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("overpass_json")
    parser.add_argument("--city", required=True)
    parser.add_argument("--state", required=True)
    parser.add_argument("--country", default="Brasil")
    asyncio.run(seed(parser.parse_args()))


if __name__ == "__main__":
    main()
