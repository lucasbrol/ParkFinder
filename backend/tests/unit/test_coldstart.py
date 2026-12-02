"""Testes unitários: calendário (feriados e tipo do dia), estimativa em cascata e clima."""
from datetime import date, datetime, timedelta, timezone

import httpx
import pytest

from app.services import coldstart
from app.services.calendar import CityCalendar, easter, national_holidays
from app.services.classification import AvailabilityLevel, ClassificationParams
from app.services.weather import OpenMeteoClient

NOW = datetime(2026, 12, 1, 18, 0, tzinfo=timezone.utc)
PARAMS = ClassificationParams(
    window_minutes=60, min_contributions=5, high_threshold=0.7, medium_threshold=0.4, model="cascade"
)
CASCADE = coldstart.CascadeParams(half_life_minutes=30, history_min=8, prior_strength=2, report_event_factor=0.8)


def votes(*found: bool, minutes_ago: float = 5, start_voter: int = 1) -> list[coldstart.Vote]:
    return [
        coldstart.Vote(start_voter + i, f, NOW - timedelta(minutes=minutes_ago)) for i, f in enumerate(found)
    ]


def run(**kw):
    base = dict(zone_votes=[], area_votes=None, zone_history=None, area_history=None, now=NOW,
                params=PARAMS, cascade=CASCADE)
    base.update(kw)
    return coldstart.estimate(**base)


# ---------- Calendário ----------

@pytest.mark.parametrize("year, expected", [(2024, date(2024, 3, 31)), (2025, date(2025, 4, 20)),
                                            (2026, date(2026, 4, 5)), (2027, date(2027, 3, 28))])
def test_pascoa(year, expected):
    assert easter(year) == expected


def test_feriados_moveis_2026():
    h = national_holidays(2026)
    assert h[date(2026, 2, 16)] == "Carnaval (segunda)"
    assert h[date(2026, 2, 17)] == "Carnaval (terça)"
    assert h[date(2026, 4, 3)] == "Sexta-feira Santa"
    assert h[date(2026, 6, 4)] == "Corpus Christi"
    assert h[date(2026, 11, 20)] == "Consciência Negra"


def test_tipo_do_dia():
    cal = CityCalendar(holidays={date(2026, 12, 8): "Feriado municipal"},
                       vacations=[(date(2026, 12, 14), date(2027, 1, 31), "Férias")])
    assert cal.day_type(date(2026, 12, 1)) == "weekday"            # terça comum
    assert cal.day_type(date(2026, 12, 5)) == "saturday"
    assert cal.day_type(date(2026, 12, 6)) == "sunday_holiday"     # domingo
    assert cal.day_type(date(2026, 12, 25)) == "sunday_holiday"    # Natal (sexta)
    assert cal.day_type(date(2026, 12, 8)) == "sunday_holiday"     # municipal (terça)
    assert cal.day_type(date(2026, 12, 15)) == "weekday_vacation"  # terça em férias
    assert cal.day_type(date(2026, 12, 19)) == "saturday"          # sábado em férias continua sábado


# ---------- Cascata ----------

def test_peso_pelo_tempo_meia_vida():
    assert coldstart.decay_weight(0, 30) == 1
    assert coldstart.decay_weight(30, 30) == pytest.approx(0.5)
    assert coldstart.decay_weight(60, 30) == pytest.approx(0.25)


def test_zona_com_dados_suficientes_usa_tempo_real():
    e = run(zone_votes=votes(True, True, True, True, False))
    assert e.source == "live_zone" and e.confidence == "medium"
    assert e.baseline_level == AvailabilityLevel.HIGH and e.baseline_index == pytest.approx(0.8)
    assert e.index == pytest.approx(0.8)  # mesmos tempos: o peso não muda a proporção


def test_votos_recentes_pesam_mais():
    recentes = votes(True, True, True, minutes_ago=1)
    antigos = votes(False, False, minutes_ago=59, start_voter=10)
    e = run(zone_votes=recentes + antigos)
    assert e.baseline_index == pytest.approx(0.6)  # 3 de 5 no modelo original
    assert e.index > 0.75                          # os 3 "sim" são de agora; os "não", de quase 1 h atrás


def test_um_voto_por_pessoa():
    repetidos = [coldstart.Vote(1, True, NOW - timedelta(minutes=m)) for m in (1, 2, 3, 4, 5)]
    e = run(zone_votes=repetidos)
    assert e.total == 1 and e.source == "none"


def test_poucos_dados_na_zona_usa_o_bairro():
    e = run(zone_votes=votes(True, True), area_votes=votes(True, True, False, False, False, False))
    assert e.source == "live_area" and e.confidence == "medium"
    assert e.index == pytest.approx(2 / 6)
    assert e.level == AvailabilityLevel.LOW
    assert e.baseline_level == AvailabilityLevel.INSUFFICIENT


def test_sem_tempo_real_usa_historico():
    e = run(zone_history=coldstart.HistoryCount(found=8, total=10))
    assert e.source == "history" and e.confidence == "low"
    assert e.index == pytest.approx(9 / 12)  # Laplace: (8 + 1) / (10 + 2)
    assert e.history_total == 10 and e.level == AvailabilityLevel.HIGH


def test_historico_pequeno_nao_conta():
    e = run(zone_history=coldstart.HistoryCount(found=3, total=3))
    assert e.source == "none" and e.level == AvailabilityLevel.INSUFFICIENT


def test_historico_do_bairro_quando_a_zona_nao_tem():
    e = run(zone_history=coldstart.HistoryCount(1, 2), area_history=coldstart.HistoryCount(2, 20))
    assert e.source == "history" and e.index == pytest.approx(3 / 22)


def test_suavizacao_puxa_para_o_historico():
    sem_prior = run(zone_votes=votes(True, True, True, True, True))
    com_prior = run(zone_votes=votes(True, True, True, True, True), zone_history=coldstart.HistoryCount(0, 10))
    assert sem_prior.index == pytest.approx(1.0)
    assert com_prior.index < 0.85  # 5 "sim" agora, mas o histórico diz que costuma estar cheio
    assert com_prior.source == "live_zone"


def test_reporte_de_evento_reduz_mas_nao_zera():
    e = run(zone_votes=votes(True, True, True, True, True), alerts={"event": 1})
    assert e.index == pytest.approx(0.8) and e.adjusted_by_reports
    e2 = run(zone_votes=votes(True, True, True, True, True), alerts={"road_closed": 2})
    assert e2.index == pytest.approx(1.0) and not e2.adjusted_by_reports  # rua fechada é só aviso
    assert e2.alerts == {"road_closed": 2}


def test_parametro_model_invalido():
    with pytest.raises(ValueError):
        ClassificationParams(window_minutes=60, min_contributions=5, high_threshold=0.7, medium_threshold=0.4,
                             model="ml")


# ---------- Clima ----------

async def test_clima_open_meteo_com_cache(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "WEATHER_ENABLED", True)
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url)
        assert "current=weather_code" in str(request.url).replace("%2C", ",")
        return httpx.Response(200, json={"current": {"weather_code": 61, "temperature_2m": 21.5,
                                                     "precipitation": 1.2}})

    client = OpenMeteoClient(transport=httpx.MockTransport(handler))
    w = await client.current(-20.52, -43.69)
    assert (w.weather_code, w.temperature_c, w.precipitation_mm) == (61, 21.5, 1.2)
    await client.current(-20.521, -43.691)  # mesma cidade (arredondado): vem do cache
    assert len(calls) == 1


async def test_clima_falha_nao_impede_contribuicao(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "WEATHER_ENABLED", True)
    client = OpenMeteoClient(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    assert await client.current(-20.52, -43.69) is None
    monkeypatch.setattr(settings, "WEATHER_ENABLED", False)
    assert await OpenMeteoClient().current(-20.52, -43.69) is None
