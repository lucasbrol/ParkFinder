"""Modelo de classificação de disponibilidade (Seção 4.6 do TCC I).

Lógica pura, sem acesso a banco, para ser testada isoladamente:

    ID = N_sim / (N_sim + N_nao)

    alta          se ID >= 0,70
    média         se 0,40 <= ID < 0,70
    baixa         se ID < 0,40
    insuficiente  se N_sim + N_nao < 5 (na janela de análise)
"""
from __future__ import annotations

import enum
from dataclasses import dataclass

from app.core.config import settings


class AvailabilityLevel(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INSUFFICIENT = "insufficient"


@dataclass(frozen=True)
class ClassificationParams:
    window_minutes: int
    min_contributions: int
    high_threshold: float
    medium_threshold: float
    # "baseline" = só a Seção 4.6 do TCC I; "cascade" = com a mitigação do cold start.
    model: str = "baseline"

    def __post_init__(self) -> None:
        if self.model not in ("baseline", "cascade"):
            raise ValueError("model deve ser 'baseline' ou 'cascade'")
        if self.window_minutes <= 0:
            raise ValueError("window_minutes deve ser positivo")
        if self.min_contributions < 1:
            raise ValueError("min_contributions deve ser >= 1")
        if not 0 <= self.medium_threshold <= self.high_threshold <= 1:
            raise ValueError("exige 0 <= medium_threshold <= high_threshold <= 1")

    @classmethod
    def from_settings(cls, **overrides: int | float | str | None) -> ClassificationParams:
        values = {
            "window_minutes": settings.AVAILABILITY_WINDOW_MINUTES,
            "min_contributions": settings.AVAILABILITY_MIN_CONTRIBUTIONS,
            "high_threshold": settings.AVAILABILITY_HIGH_THRESHOLD,
            "medium_threshold": settings.AVAILABILITY_MEDIUM_THRESHOLD,
            "model": settings.AVAILABILITY_MODEL,
        }
        values.update({k: v for k, v in overrides.items() if v is not None})
        return cls(**values)


@dataclass(frozen=True)
class AvailabilityResult:
    found_count: int
    not_found_count: int
    total: int
    availability_index: float | None
    level: AvailabilityLevel


def availability_index(found_count: int, not_found_count: int) -> float | None:
    """Proporção de contribuições favoráveis. None quando não há contribuições."""
    if found_count < 0 or not_found_count < 0:
        raise ValueError("contagens não podem ser negativas")
    total = found_count + not_found_count
    return None if total == 0 else found_count / total


def classify(found_count: int, not_found_count: int, params: ClassificationParams) -> AvailabilityResult:
    index = availability_index(found_count, not_found_count)
    total = found_count + not_found_count

    if total < params.min_contributions or index is None:
        level = AvailabilityLevel.INSUFFICIENT
    elif index >= params.high_threshold:
        level = AvailabilityLevel.HIGH
    elif index >= params.medium_threshold:
        level = AvailabilityLevel.MEDIUM
    else:
        level = AvailabilityLevel.LOW

    return AvailabilityResult(
        found_count=found_count,
        not_found_count=not_found_count,
        total=total,
        availability_index=index,
        level=level,
    )
