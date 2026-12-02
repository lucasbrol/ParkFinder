"""Proteção de dados pessoais (LGPD, Lei 13.709/2018).

- Política de Privacidade versionada e consentimento registrado (art. 8º).
- Direitos do titular (art. 18): acesso e portabilidade (exportar os dados),
  eliminação (excluir a conta) e limpeza do histórico de destinos.
- Retenção (art. 15 e 16): passado o prazo, as posições exatas são arredondadas
  numa grade de ~110 m e o vínculo com o usuário é removido. A classificação por
  região continua funcionando, porque a região já foi atribuída no registro.
"""
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import verify_password
from app.models.parking_record import ParkingRecord
from app.models.report import Report, ReportVote
from app.models.trip import Trip
from app.models.user import User
from app.repositories.parking_record_repository import ParkingRecordRepository
from app.repositories.saved_place_repository import SavedPlaceRepository
from app.repositories.trip_repository import OPEN_STATUSES, TripRepository
from app.services.errors import AuthenticationError, ConflictError


class PolicySection(BaseModel):
    title: str
    body: str


class PrivacyPolicy(BaseModel):
    version: str
    retention_days: int
    sections: list[PolicySection]


def privacy_policy() -> PrivacyPolicy:
    days = settings.RETENTION_DAYS
    sections = [
        ("Quem somos", (
            "O ParkFinder é um protótipo acadêmico do Trabalho de Conclusão de Curso de Sistemas de Informação "
            f"da UFV – Campus Rio Paranaíba. O controlador dos dados é {settings.PRIVACY_CONTACT}."
        )),
        ("Quais dados coletamos", (
            "Nome, e-mail e senha (guardada só como hash bcrypt); as respostas \"encontrei / não encontrei vaga\" "
            "com a posição do GPS, a precisão e a hora; os destinos das suas viagens; os lugares que você salvar "
            "como favoritos; os reportes de eventos que você enviar; e o clima no momento de cada resposta "
            "(obtido de um serviço público, sem dados seus)."
        )),
        ("Para que usamos", (
            "Para calcular a chance de encontrar vaga em cada região da cidade, mostrar seu histórico, seus "
            "favoritos e seus pontos, e para a avaliação científica do sistema no TCC. Não vendemos nem "
            "compartilhamos seus dados com terceiros e não os usamos para publicidade."
        )),
        ("Base legal", (
            "O seu consentimento (art. 7º, I, e art. 8º da LGPD) e a realização de estudo por órgão de pesquisa "
            "(art. 7º, IV), sempre que possível com dados anonimizados."
        )),
        ("Por quanto tempo guardamos", (
            f"As posições exatas ficam ligadas à sua conta por até {days} dias. Depois disso, elas são "
            "arredondadas para cerca de 100 metros e deixam de estar ligadas a você. Esses dados anônimos "
            "continuam sendo usados nas estatísticas por região."
        )),
        ("Seus direitos", (
            "Pelo app (Perfil → Privacidade e dados) você pode ver esta política, baixar todos os seus dados, "
            "limpar o histórico de destinos e excluir sua conta. Ao excluir a conta, seus favoritos são apagados "
            "e suas contribuições ficam anônimas e arredondadas. Excluir a conta também revoga o consentimento "
            "(art. 18 da LGPD)."
        )),
        ("Segurança", (
            "A comunicação com o servidor é autenticada por token JWT, a senha nunca é guardada em texto e o "
            "acesso ao banco é restrito. A localização só é lida com o app aberto."
        )),
        ("Serviços externos", (
            "Os mapas vêm do OpenStreetMap. A busca de endereços passa pelo nosso servidor até o Nominatim, que "
            "não vê o seu IP. O clima vem do Open-Meteo, consultado pelo servidor com a posição da cidade, não a sua."
        )),
    ]
    return PrivacyPolicy(
        version=settings.PRIVACY_POLICY_VERSION,
        retention_days=days,
        sections=[PolicySection(title=t, body=b) for t, b in sections],
    )


async def record_consent(session: AsyncSession, user: User, version: str) -> User:
    if version != settings.PRIVACY_POLICY_VERSION:
        raise ConflictError("a versão aceita não é a versão atual da política; recarregue a política")
    user.privacy_policy_version = version
    user.privacy_accepted_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(user)
    return user


# ---------- Anonimização ----------

def _snap(column):
    """Arredonda o ponto numa grade (≈110 m com 0,001°)."""
    return func.ST_SetSRID(func.ST_SnapToGrid(column, settings.RETENTION_GRID_DEGREES), 4326)


async def _anonymize(
    session: AsyncSession, *, user_id: int | None = None, before: datetime | None = None, trips_only: bool = False
) -> dict[str, int]:
    """Remove o vínculo com o usuário e arredonda as posições.

    `user_id`: só os dados desse usuário. `before`: só o que for mais antigo que isso.
    """
    now = datetime.now(timezone.utc)
    counts: dict[str, int] = {}

    trip_filter = [Trip.anonymized_at.is_(None), Trip.status.not_in(OPEN_STATUSES)]
    if user_id is not None:
        trip_filter.append(Trip.user_id == user_id)
    if before is not None:
        trip_filter.append(Trip.started_at < before)
    result = await session.execute(
        update(Trip).where(*trip_filter).values(
            destination=_snap(Trip.destination), destination_label=None, user_id=None, anonymized_at=now
        )
    )
    counts["trips"] = result.rowcount
    if trips_only:
        return counts

    rec_filter = [ParkingRecord.anonymized_at.is_(None)]
    if user_id is not None:
        rec_filter.append(ParkingRecord.user_id == user_id)
    if before is not None:
        rec_filter.append(ParkingRecord.recorded_at < before)
    result = await session.execute(
        update(ParkingRecord).where(*rec_filter).values(
            location=_snap(ParkingRecord.location), accuracy_m=None, user_id=None, anonymized_at=now
        )
    )
    counts["parking_records"] = result.rowcount

    rep_filter = [Report.anonymized_at.is_(None)]
    if user_id is not None:
        rep_filter.append(Report.user_id == user_id)
    if before is not None:
        rep_filter.append(Report.created_at < before)
    result = await session.execute(update(Report).where(*rep_filter).values(user_id=None, anonymized_at=now))
    counts["reports"] = result.rowcount

    vote_filter = [ReportVote.user_id.is_not(None)]
    if user_id is not None:
        vote_filter.append(ReportVote.user_id == user_id)
    if before is not None:
        vote_filter.append(ReportVote.created_at < before)
    result = await session.execute(update(ReportVote).where(*vote_filter).values(user_id=None))
    counts["report_votes"] = result.rowcount
    return counts


async def apply_retention(session: AsyncSession, now: datetime | None = None) -> dict[str, int]:
    """Anonimiza tudo o que passou do prazo de retenção. Pode rodar várias vezes."""
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=settings.RETENTION_DAYS)
    counts = await _anonymize(session, before=cutoff)
    await session.commit()
    return counts


async def clear_destination_history(session: AsyncSession, user: User) -> int:
    """Desvincula do usuário as viagens já encerradas (somem do histórico e dos recentes)."""
    counts = await _anonymize(session, user_id=user.id, trips_only=True)
    await session.commit()
    return counts["trips"]


async def delete_account(session: AsyncSession, user: User, password: str) -> None:
    """Exclui a conta. As contribuições continuam nas estatísticas, mas anônimas e arredondadas."""
    if not verify_password(password, user.password_hash):
        raise AuthenticationError("senha incorreta")
    await TripRepository(session).cancel_open(user.id)  # encerra a viagem em andamento
    await _anonymize(session, user_id=user.id)
    await session.delete(user)  # favoritos: ON DELETE CASCADE
    await session.commit()


async def export_data(session: AsyncSession, user: User) -> dict[str, Any]:
    """Todos os dados ligados ao usuário, em JSON (acesso e portabilidade, art. 18)."""
    records = await ParkingRecordRepository(session).search(user_id=user.id, limit=100_000)
    trips = await TripRepository(session).list_for_user(user.id, offset=0, limit=100_000)
    places = await SavedPlaceRepository(session).list_for_user(user.id)
    report_rows = (
        await session.execute(
            select(
                Report.id, Report.kind, Report.note, Report.created_at, Report.expires_at,
                func.ST_Y(Report.location).label("latitude"), func.ST_X(Report.location).label("longitude"),
            ).where(Report.user_id == user.id).order_by(Report.created_at.desc())
        )
    ).mappings().all()
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "privacy_policy_version": settings.PRIVACY_POLICY_VERSION,
        "retention_days": settings.RETENTION_DAYS,
        "user": _jsonable({
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "created_at": user.created_at,
            "privacy_policy_version": user.privacy_policy_version,
            "privacy_accepted_at": user.privacy_accepted_at,
        }),
        "parking_records": [_jsonable({k: v for k, v in r.items() if k != "user_id"}) for r in records],
        "trips": [_jsonable({k: v for k, v in t.items() if k != "user_id"}) for t in trips],
        "saved_places": [_jsonable(p) for p in places],
        "reports": [_jsonable(dict(r)) for r in report_rows],
    }


def _jsonable(row: dict[str, Any]) -> dict[str, Any]:
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in row.items()}
