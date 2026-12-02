"""Estimativa em cascata para mitigar o cold start (docs/FONTES.md, seção 3.5).

Lógica pura, sem banco, para ser testada isoladamente. Para cada região:

1. **live_zone**: a região tem o mínimo de contribuições na janela (modelo do TCC I).
2. **live_area**: senão, junta a região com as vizinhas do mesmo bairro
   (o bairro e os seus polos) e usa o conjunto, se atingir o mínimo.
3. **history**: senão, usa o histórico das últimas semanas no mesmo tipo de dia
   (dia útil, férias, sábado, domingo/feriado) e no mesmo horário (±1 h).
4. **none**: senão, "poucos dados".

Duas melhorias sobre a proporção simples do TCC I:
- **Peso pelo tempo**: cada voto vale 0,5^(idade / meia-vida); um voto de 5 min
  atrás pesa mais que um de 55 min (decaimento exponencial).
- **Suavização bayesiana**: quando há histórico, a estimativa ao vivo é puxada
  para ele com força k ("pseudo-votos"): (F + k·p0) / (W + k), onde F e W são as
  somas ponderadas de votos favoráveis e totais, e p0 é a taxa histórica com
  correção de Laplace, (sim + 1) / (total + 2). Assim, poucos votos não viram 0% ou 100%.

O modelo original continua sendo calculado (baseline) para comparação pelo escore de Brier.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.services.classification import AvailabilityLevel, ClassificationParams, classify

SOURCES = ("live_zone", "live_area", "history", "none")


@dataclass(frozen=True)
class Vote:
    voter: int
    found: bool
    recorded_at: datetime


@dataclass(frozen=True)
class HistoryCount:
    found: int
    total: int

    def rate(self) -> float:
        """Taxa com correção de Laplace: nunca exatamente 0 ou 1."""
        return (self.found + 1) / (self.total + 2)


@dataclass(frozen=True)
class CascadeParams:
    half_life_minutes: float = 30.0
    history_min: int = 8
    prior_strength: float = 2.0
    report_event_factor: float = 0.8


@dataclass
class Estimate:
    level: AvailabilityLevel
    index: float | None
    source: str
    confidence: str  # high, medium, low, none
    found_count: int
    not_found_count: int
    total: int
    effective_total: float
    history_total: int
    baseline_level: AvailabilityLevel
    baseline_index: float | None
    adjusted_by_reports: bool = False
    alerts: dict[str, int] = field(default_factory=dict)


def decay_weight(age_minutes: float, half_life_minutes: float) -> float:
    return 0.5 ** (max(age_minutes, 0.0) / half_life_minutes)


def weighted(votes: list[Vote], now: datetime, half_life: float) -> tuple[float, float]:
    """(soma ponderada dos votos favoráveis, soma ponderada de todos os votos)."""
    found = total = 0.0
    for v in votes:
        w = decay_weight((now - v.recorded_at).total_seconds() / 60, half_life)
        total += w
        found += w if v.found else 0.0
    return found, total


def dedupe_latest(votes: list[Vote]) -> list[Vote]:
    """Um voto por pessoa: vale o mais recente."""
    latest: dict[int, Vote] = {}
    for v in votes:
        cur = latest.get(v.voter)
        if cur is None or v.recorded_at > cur.recorded_at:
            latest[v.voter] = v
    return list(latest.values())


def level_for(index: float | None, params: ClassificationParams) -> AvailabilityLevel:
    if index is None:
        return AvailabilityLevel.INSUFFICIENT
    if index >= params.high_threshold:
        return AvailabilityLevel.HIGH
    if index >= params.medium_threshold:
        return AvailabilityLevel.MEDIUM
    return AvailabilityLevel.LOW


def estimate(
    *,
    zone_votes: list[Vote],
    area_votes: list[Vote] | None,
    zone_history: HistoryCount | None,
    area_history: HistoryCount | None,
    now: datetime,
    params: ClassificationParams,
    cascade: CascadeParams,
    alerts: dict[str, int] | None = None,
) -> Estimate:
    """Estima a disponibilidade de uma região.

    `area_votes`/`area_history` são do bairro inteiro (a região e as vizinhas do
    mesmo bairro); None quando a região não faz parte de um bairro com polos.
    """
    alerts = alerts or {}
    zone_votes = dedupe_latest(zone_votes)
    found_n = sum(1 for v in zone_votes if v.found)
    base = classify(found_n, len(zone_votes) - found_n, params)

    prior: HistoryCount | None = None
    for h in (zone_history, area_history):
        if h is not None and h.total >= cascade.history_min:
            prior = h
            break

    def live_index(votes: list[Vote]) -> tuple[float, float]:
        f, w = weighted(votes, now, cascade.half_life_minutes)
        if prior is not None:
            k = cascade.prior_strength
            return (f + k * prior.rate()) / (w + k), w
        return (f / w if w > 0 else 0.0), w

    area = dedupe_latest(area_votes) if area_votes else []
    if len(zone_votes) >= params.min_contributions:
        index, eff = live_index(zone_votes)
        source = "live_zone"
        confidence = "high" if len(zone_votes) >= 2 * params.min_contributions else "medium"
    elif area_votes is not None and len(area) >= params.min_contributions:
        index, eff = live_index(area)
        source = "live_area"
        confidence = "medium"
    elif prior is not None:
        # Histórico, ajustado pelos poucos votos de agora que existirem na zona.
        index, eff = live_index(zone_votes) if zone_votes else (prior.rate(), 0.0)
        source = "history"
        confidence = "low"
    else:
        index, eff = base.availability_index, weighted(zone_votes, now, cascade.half_life_minutes)[1]
        source = "none"
        confidence = "none"

    adjusted = False
    if source != "none" and index is not None and (alerts.get("event") or alerts.get("lot_closed")):
        index *= cascade.report_event_factor
        adjusted = True

    level = level_for(index, params) if source != "none" else AvailabilityLevel.INSUFFICIENT
    return Estimate(
        level=level,
        index=index,
        source=source,
        confidence=confidence,
        found_count=found_n,
        not_found_count=len(zone_votes) - found_n,
        total=len(zone_votes),
        effective_total=round(eff, 3),
        history_total=prior.total if prior is not None else 0,
        baseline_level=base.level,
        baseline_index=base.availability_index,
        adjusted_by_reports=adjusted,
        alerts=dict(alerts),
    )
