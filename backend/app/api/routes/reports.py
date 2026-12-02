"""Reportar algo: eventos temporários que afetam o estacionamento (estilo Waze)."""
from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, SessionDep
from app.repositories.city_repository import CityRepository
from app.schemas.report import ReportCreate, ReportOut, ReportVoteIn
from app.services import report_service
from app.services.errors import NotFoundError

router = APIRouter(tags=["reportes"])


@router.post("/reports", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
async def create_report(data: ReportCreate, user: CurrentUser, session: SessionDep):
    """Reporta um evento no local (rua fechada, evento/feira, fiscalização, estacionamento fechado...).

    Se já existe um reporte ativo igual por perto, o envio vira uma confirmação dele (`merged`).
    """
    return await report_service.create_report(session, user, data)


@router.get("/cities/{city_id}/reports", response_model=list[ReportOut])
async def city_reports(city_id: int, user: CurrentUser, session: SessionDep):
    """Reportes ativos da cidade."""
    if await CityRepository(session).get(city_id) is None:
        raise NotFoundError("cidade não encontrada")
    return await report_service.active_reports(session, user, city_id)


@router.post("/reports/{report_id}/vote", response_model=ReportOut)
async def vote(report_id: int, data: ReportVoteIn, user: CurrentUser, session: SessionDep):
    """"Ainda está aí?" Sim estende a validade; dois "não" encerram o reporte."""
    return await report_service.vote(session, user, report_id, data.still_there)


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def close_report(report_id: int, user: CurrentUser, session: SessionDep):
    """Encerra um reporte próprio (ex.: a rua já foi liberada)."""
    await report_service.close_own(session, user, report_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
