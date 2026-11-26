"""Acesso a dados de cidades e de suas estatísticas agregadas."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.city import City
from app.models.statistics import Statistics


class CityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, city_id: int) -> City | None:
        return await self.session.get(City, city_id)

    async def get_by_name(self, name: str, state: str, country: str = "Brasil") -> City | None:
        stmt = select(City).where(City.name == name, City.state == state.upper(), City.country == country)
        return await self.session.scalar(stmt)

    async def list_all(self) -> list[City]:
        return list((await self.session.scalars(select(City).order_by(City.name))).all())

    async def create(self, **fields) -> City:
        fields["state"] = fields["state"].upper()
        city = City(**fields)
        self.session.add(city)
        await self.session.flush()
        await self.session.refresh(city)
        return city

    async def delete(self, city: City) -> None:
        await self.session.delete(city)

    async def increment_statistics(self, city_id: int, recorded_at: datetime) -> None:
        """Atualiza o contador agregado da cidade (upsert na tabela statistics)."""
        stmt = insert(Statistics).values(city_id=city_id, total_records=1, last_update=recorded_at)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Statistics.city_id],
            set_={"total_records": Statistics.total_records + 1, "last_update": recorded_at},
        )
        await self.session.execute(stmt)

    async def get_statistics(self, city_id: int) -> Statistics | None:
        return await self.session.scalar(select(Statistics).where(Statistics.city_id == city_id))
