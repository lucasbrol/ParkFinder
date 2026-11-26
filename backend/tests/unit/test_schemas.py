"""Testes de validação dos schemas: a API rejeita entradas inválidas (HTTP 422)."""
import pytest
from pydantic import ValidationError

from app.schemas.city import CityCreate
from app.schemas.parking_record import ParkingRecordCreate
from app.schemas.region import RegionCreate
from app.schemas.user import UserCreate

QUADRADO = {"type": "Polygon", "coordinates": [[[-43.70, -20.53], [-43.69, -20.53], [-43.69, -20.52], [-43.70, -20.52], [-43.70, -20.53]]]}


def test_contribuicao_valida():
    r = ParkingRecordCreate(latitude=-20.5236, longitude=-43.6931, found_spot=True)
    assert r.found_spot is True and r.accuracy_m is None


@pytest.mark.parametrize(
    "dados",
    [
        {"latitude": 120, "longitude": -43.69, "found_spot": True},
        {"latitude": -20.5, "longitude": -200, "found_spot": True},
        {"latitude": -20.5, "longitude": -43.69},
        {"latitude": -20.5, "longitude": -43.69, "found_spot": True, "accuracy_m": -1},
    ],
)
def test_contribuicao_invalida(dados):
    with pytest.raises(ValidationError):
        ParkingRecordCreate(**dados)


def test_usuario_senha_curta():
    with pytest.raises(ValidationError):
        UserCreate(name="Lucas", email="a@b.com", password="123")


def test_usuario_senha_acima_do_limite_do_bcrypt():
    with pytest.raises(ValidationError):
        UserCreate(name="Lucas", email="a@b.com", password="é" * 40)  # 80 bytes


def test_usuario_email_invalido():
    with pytest.raises(ValidationError):
        UserCreate(name="Lucas", email="nao-e-email", password="12345678")


def test_cidade_uf_com_duas_letras():
    CityCreate(name="Ouro Branco", state="MG", latitude=-20.52, longitude=-43.69)
    with pytest.raises(ValidationError):
        CityCreate(name="Ouro Branco", state="Minas", latitude=-20.52, longitude=-43.69)


def test_regiao_aceita_polygon_e_multipolygon():
    RegionCreate(name="Centro", geometry=QUADRADO)
    RegionCreate(name="Centro", geometry={"type": "MultiPolygon", "coordinates": [QUADRADO["coordinates"]]})


@pytest.mark.parametrize(
    "geometria",
    [
        {"type": "Point", "coordinates": [-43.69, -20.52]},
        {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]]},  # gravata-borboleta
        {"type": "Polygon", "coordinates": [[[-430, -20], [-43, -20], [-43, -21], [-430, -20]]]},
        {"type": "Polygon"},
    ],
)
def test_regiao_rejeita_geometria_invalida(geometria):
    with pytest.raises(ValidationError):
        RegionCreate(name="X", geometry=geometria)
