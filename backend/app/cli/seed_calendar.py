"""Carrega feriados municipais e férias escolares de um CSV.

Colunas: tipo (feriado | ferias), nome, inicio (AAAA-MM-DD), fim (AAAA-MM-DD, opcional).
Linhas começando com # são ignoradas. Recarregar o mesmo arquivo não duplica:
cada (tipo, nome, início) é substituído.

    docker compose exec backend python -m app.cli.seed_calendar /data/calendario/ouro_branco.csv \
        --city "Ouro Branco" --state MG
"""
import argparse
import asyncio
import csv
from datetime import date
from pathlib import Path

from sqlalchemy import delete

from app.db.session import SessionLocal, engine
from app.models.special_day import SpecialDay
from app.repositories.city_repository import CityRepository

KINDS = {"feriado": "holiday", "holiday": "holiday", "ferias": "school_vacation", "férias": "school_vacation",
         "school_vacation": "school_vacation"}


def read_rows(path: Path) -> list[dict]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    rows = []
    for raw in csv.DictReader(lines):
        kind = KINDS.get(raw["tipo"].strip().lower())
        if kind is None:
            raise SystemExit(f"tipo inválido: {raw['tipo']!r} (use feriado ou ferias)")
        start = date.fromisoformat(raw["inicio"].strip())
        end = date.fromisoformat(raw["fim"].strip()) if (raw.get("fim") or "").strip() else start
        if end < start:
            raise SystemExit(f"fim antes do início em {raw['nome']!r}")
        rows.append({"kind": kind, "name": raw["nome"].strip(), "start_date": start, "end_date": end})
    return rows


async def seed(args: argparse.Namespace) -> None:
    rows = read_rows(Path(args.csv))
    async with SessionLocal() as session:
        city = await CityRepository(session).get_by_name(args.city, args.state)
        if city is None:
            raise SystemExit(f"cidade {args.city}/{args.state} não cadastrada")
        for row in rows:
            await session.execute(
                delete(SpecialDay).where(
                    SpecialDay.city_id == city.id, SpecialDay.kind == row["kind"],
                    SpecialDay.name == row["name"], SpecialDay.start_date == row["start_date"],
                )
            )
            session.add(SpecialDay(city_id=city.id, **row))
            print(f"  + {row['kind']}: {row['name']} ({row['start_date']} a {row['end_date']})")
        await session.commit()
    await engine.dispose()
    print(f"{len(rows)} data(s) carregada(s) para {args.city}/{args.state}.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv")
    parser.add_argument("--city", required=True)
    parser.add_argument("--state", required=True)
    asyncio.run(seed(parser.parse_args()))


if __name__ == "__main__":
    main()
