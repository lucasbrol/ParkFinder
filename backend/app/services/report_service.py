"""Reportes de eventos temporários, no estilo do Waze (crowdsensing participativo de eventos).

Regras:
- Cada tipo expira sozinho (DURATIONS). Quem passa perto responde "ainda está aí?":
  "sim" estende a validade; dois "não" a mais que os "sim" encerram o reporte.
- Um reporte igual (mesmo tipo, a até 150 m) já ativo não é duplicado: vira uma confirmação.
- Limite de 10 reportes por pessoa por hora, contra abuso.
- Só "evento/feira" e "estacionamento fechado" afetam a chance da região, e só reduzindo
  (REPORT_EVENT_FACTOR), nunca zerando. Rua fechada e fiscalização aparecem como aviso.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.region_repository import RegionRepository
from app.repositories.report_repository import ReportRepository
from app.schemas.report import ReportCreate, ReportOut
from app.services.errors import ConflictError, ForbiddenError, NotFoundError

DURATIONS = {
    "road_closed": timedelta(hours=3),
    "event": timedelta(hours=4),
    "enforcement": timedelta(hours=2),
    "lot_closed": timedelta(hours=4),
    "other": timedelta(hours=2),
}
MAX_LIFETIME = timedelta(hours=12)
DUPLICATE_RADIUS_M = 150.0
MAX_PER_HOUR = 10
DENIALS_TO_CLOSE = 2


class OutsideServiceArea(ConflictError):
    status_code = 422


async def create_report(session: AsyncSession, user: User, data: ReportCreate) -> ReportOut:
    now = datetime.now(timezone.utc)
    repo = ReportRepository(session)
    if await repo.count_by_user_since(user.id, now - timedelta(hours=1)) >= MAX_PER_HOUR:
        raise ConflictError("muitos reportes em pouco tempo; tente mais tarde")

    region = await RegionRepository(session).find_containing(latitude=data.latitude, longitude=data.longitude)
    if region is None:
        raise OutsideServiceArea("este local fica fora das regiões atendidas")

    existing = await repo.find_similar_active(
        kind=data.kind, latitude=data.latitude, longitude=data.longitude, radius_m=DUPLICATE_RADIUS_M, now=now
    )
    if existing is not None:
        report = await repo.get_model(existing)
        if report.user_id != user.id:
            try:
                await _apply_vote(session, report.id, user, still_there=True, now=now)
            except ConflictError:
                pass  # já tinha confirmado: nada a fazer
        await session.commit()
        out = await repo.get(existing, user_id=user.id)
        return ReportOut(**out, merged=True)

    report_id = await repo.create(
        city_id=region.city_id, region_id=region.id, user_id=user.id, kind=data.kind, note=data.note,
        latitude=data.latitude, longitude=data.longitude, expires_at=now + DURATIONS[data.kind],
    )
    await session.commit()
    return ReportOut(**await repo.get(report_id, user_id=user.id))


async def _apply_vote(session: AsyncSession, report_id: int, user: User, *, still_there: bool, now: datetime) -> None:
    repo = ReportRepository(session)
    report = await repo.get_model(report_id)
    if not await repo.add_vote(report_id=report_id, user_id=user.id, still_there=still_there):
        raise ConflictError("você já respondeu sobre este reporte")
    if still_there:
        # "Ainda está aí": estende por metade da duração, até 12 h desde a criação.
        extended = max(report.expires_at, now + DURATIONS[report.kind] / 2)
        await repo.update(
            report_id,
            confirmations=report.confirmations + 1,
            expires_at=min(extended, report.created_at + MAX_LIFETIME),
        )
    else:
        denials = report.denials + 1
        values = {"denials": denials}
        if denials >= DENIALS_TO_CLOSE and denials > report.confirmations:
            values["expires_at"] = now
        await repo.update(report_id, **values)


async def vote(session: AsyncSession, user: User, report_id: int, still_there: bool) -> ReportOut:
    now = datetime.now(timezone.utc)
    repo = ReportRepository(session)
    report = await repo.get_model(report_id)
    if report is None or report.expires_at <= now:
        raise NotFoundError("reporte não encontrado ou já encerrado")
    if report.user_id == user.id:
        raise ConflictError("você não pode votar no próprio reporte")
    await _apply_vote(session, report_id, user, still_there=still_there, now=now)
    await session.commit()
    return ReportOut(**await repo.get(report_id, user_id=user.id))


async def close_own(session: AsyncSession, user: User, report_id: int) -> None:
    repo = ReportRepository(session)
    report = await repo.get_model(report_id)
    if report is None:
        raise NotFoundError("reporte não encontrado")
    if report.user_id != user.id:
        raise ForbiddenError("só quem reportou pode encerrar")
    await repo.update(report_id, expires_at=datetime.now(timezone.utc))
    await session.commit()


async def active_reports(session: AsyncSession, user: User, city_id: int) -> list[ReportOut]:
    rows = await ReportRepository(session).active_for_city(
        city_id, now=datetime.now(timezone.utc), user_id=user.id
    )
    return [ReportOut(**r) for r in rows]
