"""Testes unitários: níveis, sequência de dias, distância e importação do OSM."""
import json
from datetime import date
from pathlib import Path

import pytest

from app.cli.seed_parking_lots import parse
from app.services.progress_service import level_for, streak_from
from app.services.trip_service import distance_m

REPO = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("points", "level", "next_level"),
    [
        (0, "Iniciante", "Colaborador"),
        (49, "Iniciante", "Colaborador"),
        (50, "Colaborador", "Parceiro das vagas"),
        (400, "Guardião das vagas", "Lenda do estacionamento"),
        (5000, "Lenda do estacionamento", None),
    ],
)
def test_niveis(points, level, next_level):
    _, name, nxt, _ = level_for(points)
    assert (name, nxt) == (level, next_level)


def test_sequencia_de_dias():
    hoje = date(2026, 11, 26)
    d = lambda n: date(2026, 11, 26 - n)  # noqa: E731
    assert streak_from([d(0), d(1), d(2)], hoje) == 3
    assert streak_from([d(1), d(2)], hoje) == 2          # ainda não contribuiu hoje: conta até ontem
    assert streak_from([d(0), d(2), d(3)], hoje) == 1    # falhou ontem
    assert streak_from([d(3)], hoje) == 0
    assert streak_from([], hoje) == 0


def test_distancia_haversine():
    # Centro -> Pioneiros (pontos do OSM): ~2,2 km
    assert 2000 < distance_m(-20.5235667, -43.6931370, -20.5106195, -43.7101931) < 2400
    assert distance_m(-20.5, -43.7, -20.5, -43.7) == 0


def test_importacao_dos_estacionamentos_do_osm():
    data = json.loads((REPO / "data/raw/osm_ouro_branco_estacionamentos_2026-11-26.json").read_text(encoding="utf-8"))
    lots = parse(data["elements"])
    assert len(lots) == 9
    assert all(lot["source"] == "osm" and lot["osm_id"].startswith(("node/", "way/", "relation/")) for lot in lots)
    pagos = [lot for lot in lots if lot["fee"] is True]
    assert len(pagos) == 1 and pagos[0]["access"] == "customers"


def test_importacao_ignora_quem_nao_e_estacionamento():
    elements = [
        {"type": "way", "id": 1, "tags": {"parking:both": "lane"}, "center": {"lat": 1, "lon": 2}},
        {"type": "node", "id": 2, "tags": {"amenity": "parking", "capacity": "abc"}, "lat": 1, "lon": 2},
    ]
    lots = parse(elements)
    assert len(lots) == 1 and lots[0]["capacity"] is None
