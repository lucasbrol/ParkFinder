"""Testes da API que não dependem de banco de dados."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_registro_exige_autenticacao():
    response = client.post(
        "/api/v1/parking-records", json={"latitude": -20.52, "longitude": -43.69, "found_spot": True}
    )
    assert response.status_code == 401


def test_documentacao_openapi_lista_rotas_principais():
    paths = client.get("/openapi.json").json()["paths"]
    for path in (
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/parking-records",
        "/api/v1/cities/{city_id}/availability",
        "/api/v1/regions/locate",
    ):
        assert path in paths
