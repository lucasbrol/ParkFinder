"""Testes do proxy do Nominatim com um servidor simulado (sem acessar a internet)."""
import time

import httpx
import pytest

from app.services.geocoding import GeocodingUnavailable, NominatimClient

RESULTADO = [{
    "display_name": "Praça Sagrado Coração de Jesus, Centro, Ouro Branco, Minas Gerais, Brasil",
    "lat": "-20.5236", "lon": "-43.6931", "category": "place", "type": "square",
}]


def cliente(handler, **kw):
    return NominatimClient(base_url="https://nominatim.test", user_agent="teste/1.0",
                           transport=httpx.MockTransport(handler), **kw)


async def test_busca_resume_rotulo_e_envia_parametros_da_politica():
    pedidos = []

    def handler(request: httpx.Request):
        pedidos.append(request)
        return httpx.Response(200, json=RESULTADO)

    geo = cliente(handler, min_interval_s=0)
    out = await geo.search("praça centro", near=(-20.52, -43.69))
    assert out[0]["label"] == "Praça Sagrado Coração de Jesus, Centro, Ouro Branco"
    assert out[0]["latitude"] == pytest.approx(-20.5236)
    req = pedidos[0]
    assert req.headers["User-Agent"] == "teste/1.0"
    assert req.url.params["format"] == "jsonv2"
    assert req.url.params["countrycodes"] == "br"
    assert req.url.params["bounded"] == "1" and "viewbox" in req.url.params


async def test_cache_evita_nova_requisicao():
    geo = cliente(lambda r: httpx.Response(200, json=RESULTADO), min_interval_s=0)
    await geo.search("centro")
    await geo.search("centro")
    assert geo.requests_made == 1


async def test_limite_de_uma_requisicao_por_segundo():
    geo = cliente(lambda r: httpx.Response(200, json=RESULTADO), min_interval_s=0.3)
    inicio = time.monotonic()
    await geo.search("a1x")
    await geo.search("b2y")
    assert time.monotonic() - inicio >= 0.3
    assert geo.requests_made == 2


async def test_falha_do_servico_vira_503():
    geo = cliente(lambda r: httpx.Response(500), min_interval_s=0)
    with pytest.raises(GeocodingUnavailable) as exc:
        await geo.search("centro")
    assert exc.value.status_code == 503


async def test_reverse_sem_resultado():
    geo = cliente(lambda r: httpx.Response(200, json={"error": "Unable to geocode"}), min_interval_s=0)
    assert await geo.reverse(-20.5, -43.7) is None
