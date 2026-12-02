"""Calendário da cidade: feriados municipais e férias escolares (administrador).

Os feriados nacionais são calculados automaticamente e não precisam ser cadastrados.
"""
from datetime import date

from fastapi import APIRouter, Response, status
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import or_, select

from app.api.deps import AdminUser, SessionDep
from app.models.special_day import SpecialDay
from app.repositories.city_repository import CityRepository
from app.services.calendar import national_holidays
from app.services.errors import NotFoundError

router = APIRouter(tags=["calendário"])


class SpecialDayCreate(BaseModel):
    kind: str = Field(..., pattern="^(holiday|school_vacation)$")
    name: str = Field(..., min_length=2, max_length=120)
    start_date: date
    end_date: date | None = Field(None, description="Omitido = um dia só")

    @model_validator(mode="after")
    def _range(self):
        if self.end_date is None:
            self.end_date = self.start_date
        if self.end_date < self.start_date:
            raise ValueError("end_date deve ser igual ou posterior a start_date")
        return self


class SpecialDayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None
    city_id: int | None
    kind: str
    name: str
    start_date: date
    end_date: date
    national: bool = False


@router.get("/cities/{city_id}/special-days", response_model=list[SpecialDayOut])
async def list_special_days(city_id: int, session: SessionDep, year: int | None = None):
    """Feriados e férias cadastrados, mais os feriados nacionais do ano (padrão: o atual)."""
    if await CityRepository(session).get(city_id) is None:
        raise NotFoundError("cidade não encontrada")
    rows = (
        await session.scalars(
            select(SpecialDay)
            .where(or_(SpecialDay.city_id == city_id, SpecialDay.city_id.is_(None)))
            .order_by(SpecialDay.start_date)
        )
    ).all()
    year = year or date.today().year
    national = [
        SpecialDayOut(id=None, city_id=None, kind="holiday", name=name, start_date=d, end_date=d, national=True)
        for d, name in sorted(national_holidays(year).items())
    ]
    return national + [SpecialDayOut.model_validate(r) for r in rows]


@router.post("/cities/{city_id}/special-days", response_model=SpecialDayOut, status_code=status.HTTP_201_CREATED)
async def create_special_day(city_id: int, data: SpecialDayCreate, _: AdminUser, session: SessionDep):
    if await CityRepository(session).get(city_id) is None:
        raise NotFoundError("cidade não encontrada")
    row = SpecialDay(city_id=city_id, **data.model_dump())
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.delete("/special-days/{day_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_special_day(day_id: int, _: AdminUser, session: SessionDep):
    row = await session.get(SpecialDay, day_id)
    if row is None:
        raise NotFoundError("data não encontrada")
    await session.delete(row)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
