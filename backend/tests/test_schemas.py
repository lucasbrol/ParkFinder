"""Testes de validação dos schemas. Garantem que a API rejeita entradas inválidas."""
import pytest
from pydantic import ValidationError

from app.schemas.measurement import MeasurementCreate


def test_measurement_create_valido():
    m = MeasurementCreate(latitude=-19.66, longitude=-48.93, status="free")
    assert m.status == "free"
    assert m.source == "crowdsensing"  # valor padrão


def test_latitude_fora_do_intervalo():
    with pytest.raises(ValidationError):
        MeasurementCreate(latitude=120.0, longitude=-48.93, status="free")


def test_status_invalido():
    with pytest.raises(ValidationError):
        MeasurementCreate(latitude=-19.66, longitude=-48.93, status="talvez")


def test_source_invalida():
    with pytest.raises(ValidationError):
        MeasurementCreate(
            latitude=-19.66, longitude=-48.93, status="free", source="drone"
        )
