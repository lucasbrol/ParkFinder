"""Testes unitários do modelo de classificação (Seção 4.6 / Quadro 3 do TCC I)."""
import pytest

from app.services.classification import (
    AvailabilityLevel,
    ClassificationParams,
    availability_index,
    classify,
)

PARAMS = ClassificationParams(window_minutes=60, min_contributions=5, high_threshold=0.70, medium_threshold=0.40)


@pytest.mark.parametrize(
    ("found", "not_found", "expected"),
    [
        (7, 3, AvailabilityLevel.HIGH),      # ID = 0,70 (limite inferior de "alta")
        (10, 0, AvailabilityLevel.HIGH),     # ID = 1,00
        (69, 31, AvailabilityLevel.MEDIUM),  # ID = 0,69
        (4, 6, AvailabilityLevel.MEDIUM),    # ID = 0,40 (limite inferior de "média")
        (39, 61, AvailabilityLevel.LOW),     # ID = 0,39
        (0, 5, AvailabilityLevel.LOW),       # ID = 0,00
        (4, 0, AvailabilityLevel.INSUFFICIENT),  # só 4 contribuições
        (0, 0, AvailabilityLevel.INSUFFICIENT),  # nenhuma contribuição
    ],
)
def test_classificacao_segue_quadro_3(found, not_found, expected):
    assert classify(found, not_found, PARAMS).level is expected


def test_minimo_de_cinco_contribuicoes_e_inclusivo():
    assert classify(5, 0, PARAMS).level is AvailabilityLevel.HIGH
    assert classify(4, 0, PARAMS).level is AvailabilityLevel.INSUFFICIENT


def test_indice_e_reportado_mesmo_com_informacao_insuficiente():
    result = classify(3, 1, PARAMS)
    assert result.level is AvailabilityLevel.INSUFFICIENT
    assert result.availability_index == pytest.approx(0.75)
    assert result.total == 4


def test_indice_de_disponibilidade():
    assert availability_index(3, 1) == pytest.approx(0.75)
    assert availability_index(0, 0) is None
    with pytest.raises(ValueError):
        availability_index(-1, 2)


def test_parametros_calibraveis():
    flexivel = ClassificationParams(window_minutes=120, min_contributions=2, high_threshold=0.8, medium_threshold=0.5)
    assert classify(2, 0, flexivel).level is AvailabilityLevel.HIGH
    assert classify(3, 1, flexivel).level is AvailabilityLevel.MEDIUM  # 0,75 < 0,80


@pytest.mark.parametrize(
    "kwargs",
    [
        {"window_minutes": 0},
        {"min_contributions": 0},
        {"high_threshold": 0.3, "medium_threshold": 0.5},
        {"high_threshold": 1.2},
    ],
)
def test_parametros_invalidos(kwargs):
    base = {"window_minutes": 60, "min_contributions": 5, "high_threshold": 0.7, "medium_threshold": 0.4}
    with pytest.raises(ValueError):
        ClassificationParams(**(base | kwargs))


def test_parametros_padrao_vem_das_configuracoes():
    params = ClassificationParams.from_settings()
    assert (params.window_minutes, params.min_contributions) == (60, 5)
    assert (params.high_threshold, params.medium_threshold) == (0.70, 0.40)
    assert ClassificationParams.from_settings(window_minutes=30).window_minutes == 30
