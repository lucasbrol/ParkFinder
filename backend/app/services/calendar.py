"""Calendário: feriados e tipo do dia, usados para comparar o histórico com dias parecidos.

Tipos de dia:
- "weekday": segunda a sexta comum;
- "weekday_vacation": segunda a sexta em férias escolares (cadastradas por cidade);
- "saturday": sábado;
- "sunday_holiday": domingo ou feriado (nacional, calculado aqui, ou municipal, cadastrado).

Feriados nacionais: Lei 662/1949 (com as alterações das Leis 6.802/1980, 10.607/2002 e
14.759/2023). Carnaval, Sexta-feira Santa e Corpus Christi dependem da Páscoa, calculada
pelo algoritmo de Meeus/Jones/Butcher. Carnaval e Corpus Christi são pontos facultativos
na esfera federal, mas o movimento do comércio nesses dias é de feriado, então entram aqui.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.special_day import SpecialDay

DAY_TYPE_LABELS = {
    "weekday": "dias úteis",
    "weekday_vacation": "dias úteis de férias escolares",
    "saturday": "sábados",
    "sunday_holiday": "domingos e feriados",
}


def easter(year: int) -> date:
    """Domingo de Páscoa (calendário gregoriano), algoritmo de Meeus/Jones/Butcher."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7  # noqa: E741 (nome do algoritmo)
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


@lru_cache(maxsize=32)
def national_holidays(year: int) -> dict[date, str]:
    e = easter(year)
    return {
        date(year, 1, 1): "Confraternização Universal",
        e - timedelta(days=48): "Carnaval (segunda)",
        e - timedelta(days=47): "Carnaval (terça)",
        e - timedelta(days=2): "Sexta-feira Santa",
        date(year, 4, 21): "Tiradentes",
        date(year, 5, 1): "Dia do Trabalho",
        e + timedelta(days=60): "Corpus Christi",
        date(year, 9, 7): "Independência",
        date(year, 10, 12): "Nossa Senhora Aparecida",
        date(year, 11, 2): "Finados",
        date(year, 11, 15): "Proclamação da República",
        date(year, 11, 20): "Consciência Negra",
        date(year, 12, 25): "Natal",
    }


@dataclass
class CityCalendar:
    """Feriados municipais e férias escolares de uma cidade (mais os nacionais)."""

    holidays: dict[date, str] = field(default_factory=dict)
    vacations: list[tuple[date, date, str]] = field(default_factory=list)

    def holiday_name(self, d: date) -> str | None:
        return self.holidays.get(d) or national_holidays(d.year).get(d)

    def in_vacation(self, d: date) -> bool:
        return any(start <= d <= end for start, end, _ in self.vacations)

    def day_type(self, d: date) -> str:
        if d.weekday() == 6 or self.holiday_name(d):
            return "sunday_holiday"
        if d.weekday() == 5:
            return "saturday"
        return "weekday_vacation" if self.in_vacation(d) else "weekday"


async def load_city_calendar(session: AsyncSession, city_id: int) -> CityCalendar:
    rows = (
        await session.scalars(
            select(SpecialDay).where(or_(SpecialDay.city_id == city_id, SpecialDay.city_id.is_(None)))
        )
    ).all()
    cal = CityCalendar()
    for row in rows:
        if row.kind == "holiday":
            d = row.start_date
            while d <= row.end_date:
                cal.holidays[d] = row.name
                d += timedelta(days=1)
        else:
            cal.vacations.append((row.start_date, row.end_date, row.name))
    return cal
