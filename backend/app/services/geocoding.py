"""Proxy de geocodificação para o Nominatim (OpenStreetMap).

Cumpre a política de uso do serviço (https://operations.osmfoundation.org/policies/nominatim/):
- no máximo 1 requisição por segundo (fila com espera);
- identificação da aplicação no User-Agent;
- cache dos resultados, para não repetir consultas;
- busca apenas quando o usuário confirma (o app não faz autocompletar).

Também protege a privacidade: o Nominatim vê o servidor, não o IP do motorista.
"""
import asyncio
import time
from collections import OrderedDict
from typing import Any

import httpx

from app.core.config import settings
from app.services.errors import DomainError


class GeocodingUnavailable(DomainError):
    status_code = 503


def _short_label(display_name: str, parts: int = 3) -> str:
    return ", ".join(p.strip() for p in display_name.split(",")[:parts])


class NominatimClient:
    def __init__(
        self,
        base_url: str | None = None,
        user_agent: str | None = None,
        cache_size: int | None = None,
        min_interval_s: float = 1.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = (base_url or settings.NOMINATIM_URL).rstrip("/")
        self.user_agent = user_agent or settings.NOMINATIM_USER_AGENT
        self.cache_size = cache_size or settings.GEOCODE_CACHE_SIZE
        self.min_interval_s = min_interval_s
        self.transport = transport
        self._cache: OrderedDict[tuple, Any] = OrderedDict()
        self._lock = asyncio.Lock()
        self._last_request = 0.0
        self.requests_made = 0

    async def _get(self, path: str, params: dict[str, Any]) -> Any:
        key = (path, tuple(sorted(params.items())))
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]

        async with self._lock:  # serializa e espaça as chamadas (1 req/s)
            wait = self.min_interval_s - (time.monotonic() - self._last_request)
            if wait > 0:
                # Folga de 50 ms: no Windows o sleep pode acordar alguns ms antes
                # e o limite da política é absoluto.
                await asyncio.sleep(wait + 0.05)
            try:
                async with httpx.AsyncClient(
                    base_url=self.base_url,
                    headers={"User-Agent": self.user_agent, "Accept-Language": "pt-BR"},
                    timeout=10,
                    transport=self.transport,
                ) as client:
                    response = await client.get(path, params={**params, "format": "jsonv2"})
                    response.raise_for_status()
                    data = response.json()
            except (httpx.HTTPError, ValueError) as exc:
                raise GeocodingUnavailable("serviço de geocodificação indisponível no momento") from exc
            finally:
                self._last_request = time.monotonic()
                self.requests_made += 1

        self._cache[key] = data
        if len(self._cache) > self.cache_size:
            self._cache.popitem(last=False)
        return data

    async def search(
        self, query: str, *, near: tuple[float, float] | None = None, limit: int = 5
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"q": query.strip(), "limit": limit, "countrycodes": "br"}
        if near is not None:  # restringe a uma caixa de ~9 km em torno da cidade
            lat, lon = near
            d = 0.08
            params["viewbox"] = f"{lon - d},{lat + d},{lon + d},{lat - d}"
            params["bounded"] = 1
        data = await self._get("/search", params)
        return [
            {
                "label": _short_label(item.get("display_name", "")),
                "full_label": item.get("display_name"),
                "latitude": float(item["lat"]),
                "longitude": float(item["lon"]),
                "category": item.get("category"),
                "type": item.get("type"),
            }
            for item in data
        ]

    async def reverse(self, latitude: float, longitude: float) -> dict[str, Any] | None:
        params = {"lat": round(latitude, 5), "lon": round(longitude, 5), "zoom": 18}
        data = await self._get("/reverse", params)
        if not data or "error" in data:
            return None
        return {
            "label": _short_label(data.get("display_name", ""), parts=2),
            "full_label": data.get("display_name"),
            "latitude": float(data["lat"]),
            "longitude": float(data["lon"]),
            "category": data.get("category"),
            "type": data.get("type"),
        }


nominatim = NominatimClient()


def get_geocoder() -> NominatimClient:
    """Dependência do FastAPI (pode ser substituída nos testes)."""
    return nominatim
