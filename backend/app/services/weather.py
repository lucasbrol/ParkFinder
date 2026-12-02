"""Clima atual pelo Open-Meteo (gratuito, sem chave, licença CC BY 4.0).

Só é registrado em cada contribuição (ainda não entra no cálculo). A consulta usa
a posição da CIDADE, não a do usuário, e o resultado fica em cache por 15 min.
Qualquer falha devolve None: o clima nunca impede uma contribuição.
"""
import time
from dataclasses import dataclass

import httpx

from app.core.config import settings


@dataclass(frozen=True)
class Weather:
    weather_code: int | None
    temperature_c: float | None
    precipitation_mm: float | None


class OpenMeteoClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None, timeout_s: float = 3.0) -> None:
        self.transport = transport
        self.timeout_s = timeout_s
        self._cache: dict[tuple[float, float], tuple[float, Weather]] = {}

    async def current(self, latitude: float, longitude: float) -> Weather | None:
        if not settings.WEATHER_ENABLED:
            return None
        key = (round(latitude, 2), round(longitude, 2))
        cached = self._cache.get(key)
        if cached and time.monotonic() - cached[0] < settings.WEATHER_CACHE_MINUTES * 60:
            return cached[1]
        params = {
            "latitude": key[0],
            "longitude": key[1],
            "current": "weather_code,temperature_2m,precipitation",
            "timezone": "UTC",
        }
        try:
            async with httpx.AsyncClient(transport=self.transport, timeout=self.timeout_s) as client:
                response = await client.get(settings.OPEN_METEO_URL, params=params)
                response.raise_for_status()
                current = response.json().get("current") or {}
        except (httpx.HTTPError, ValueError):
            return None
        weather = Weather(
            weather_code=current.get("weather_code"),
            temperature_c=current.get("temperature_2m"),
            precipitation_mm=current.get("precipitation"),
        )
        self._cache[key] = (time.monotonic(), weather)
        return weather


_client = OpenMeteoClient()


def get_weather_client() -> OpenMeteoClient:
    return _client
