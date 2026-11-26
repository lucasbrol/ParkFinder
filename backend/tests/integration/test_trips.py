"""Integração: estacionamentos, fluxo de viagem, progresso, avaliação e geocodificação."""
import httpx
import pytest
from sqlalchemy import text

from app.main import app
from app.services.geocoding import NominatimClient, get_geocoder
from tests.integration.conftest import PONTO_CENTRO, PONTO_FORA, PONTO_PIONEIROS, make_user

API = "/api/v1"


async def criar_lote(client, admin, city_id, lat, lon, **extra):
    r = await client.post(
        f"{API}/cities/{city_id}/parking-lots", json={"latitude": lat, "longitude": lon, **extra}, headers=admin
    )
    assert r.status_code == 201, r.text
    return r.json()


async def iniciar(client, headers, ponto, label=None):
    r = await client.post(f"{API}/trips", json={**ponto, "label": label}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


async def feedback(client, headers, trip_id, found, **gps):
    return await client.post(f"{API}/trips/{trip_id}/feedback", json={"found_spot": found, **gps}, headers=headers)


# ---------- Estacionamentos ----------

async def test_estacionamentos_por_cidade_e_proximidade(client, admin, city):
    perto = await criar_lote(client, admin, city["id"], -20.5252, -43.6950, name="Pago do Centro", fee=True,
                             price_info="R$ 5,00/hora")
    await criar_lote(client, admin, city["id"], -20.5240, -43.6935, name="Gratuito", fee=False)
    await criar_lote(client, admin, city["id"], -20.5600, -43.6000, name="Longe")

    todos = (await client.get(f"{API}/cities/{city['id']}/parking-lots")).json()
    assert len(todos) == 3 and perto["source"] == "levantamento"

    r = await client.get(f"{API}/parking-lots/nearby", params={**PONTO_CENTRO, "radius_m": 800})
    nomes = [lot["name"] for lot in r.json()]
    assert nomes == ["Pago do Centro", "Gratuito"]  # ~20 m e ~190 m; "Longe" fica fora do raio
    assert r.json()[0]["distance_m"] < r.json()[1]["distance_m"]


async def test_somente_admin_gerencia_estacionamentos(client, admin, city):
    comum = await make_user(client, "comum@teste.com")
    r = await client.post(f"{API}/cities/{city['id']}/parking-lots", json={"latitude": -20.5, "longitude": -43.7},
                          headers=comum)
    assert r.status_code == 403
    lote = await criar_lote(client, admin, city["id"], -20.5252, -43.6950)
    r = await client.patch(f"{API}/parking-lots/{lote['id']}", json={"name": "Novo nome", "fee": True}, headers=admin)
    assert r.json()["name"] == "Novo nome" and r.json()["fee"] is True
    r = await client.patch(f"{API}/parking-lots/{lote['id']}", json={"latitude": -20.5}, headers=admin)
    assert r.status_code == 422  # latitude sem longitude
    assert (await client.delete(f"{API}/parking-lots/{lote['id']}", headers=admin)).status_code == 204


# ---------- Viagens ----------

async def test_viagem_mostra_chance_e_estacionamentos_do_destino(client, admin, city):
    await criar_lote(client, admin, city["id"], -20.5252, -43.6950, name="Pago do Centro", fee=True)
    for i in range(5):  # 4 sim, 1 não no Centro -> alta (0,80)
        await client.post(f"{API}/parking-records", json={**PONTO_CENTRO, "found_spot": i < 4},
                          headers=await make_user(client, f"c{i}@teste.com"))

    motorista = await make_user(client, "motorista@teste.com")
    trip = await iniciar(client, motorista, PONTO_CENTRO, label="Praça do Centro")
    assert trip["status"] == "active" and trip["region_name"] == "Centro"
    assert (trip["shown_level"], trip["shown_index"], trip["shown_total"]) == ("high", 0.8, 5)
    assert trip["availability"]["properties"]["level"] == "high"
    assert [lot["name"] for lot in trip["nearby_parking_lots"]] == ["Pago do Centro"]
    assert trip["destination_label"] == "Praça do Centro"


async def test_destino_fora_das_regioes(client, city):
    trip = await iniciar(client, await make_user(client, "m@teste.com"), PONTO_FORA)
    assert trip["region_id"] is None and trip["availability"] is None and trip["shown_level"] is None


async def test_feedback_vira_contribuicao_da_regiao_do_destino(client, city):
    motorista = await make_user(client, "m@teste.com")
    trip = await iniciar(client, motorista, PONTO_PIONEIROS)
    r = await feedback(client, motorista, trip["id"], True)
    assert r.status_code == 200
    done = r.json()
    assert done["status"] == "completed" and done["found_spot"] is True and done["record_id"]

    historico = (await client.get(f"{API}/parking-records/me", headers=motorista)).json()
    assert historico[0]["origin"] == "trip" and historico[0]["region_name"] == "Pioneiros"
    disp = (await client.get(f"{API}/cities/{city['id']}/availability", params={"min_contributions": 1})).json()
    pioneiros = next(f for f in disp["features"] if f["properties"]["region_name"] == "Pioneiros")
    assert pioneiros["properties"]["found_count"] == 1

    # Segundo feedback para a mesma viagem é recusado.
    assert (await feedback(client, motorista, trip["id"], False)).status_code == 409


async def test_gps_longe_do_destino_usa_o_destino(client, city):
    motorista = await make_user(client, "m@teste.com")
    trip = await iniciar(client, motorista, PONTO_CENTRO)
    await feedback(client, motorista, trip["id"], False, **PONTO_PIONEIROS)  # ~2 km do destino
    registro = (await client.get(f"{API}/parking-records/me", headers=motorista)).json()[0]
    assert registro["region_name"] == "Centro"
    assert registro["latitude"] == pytest.approx(PONTO_CENTRO["latitude"])


async def test_feedback_e_datado_na_chegada(client, city, db):
    motorista = await make_user(client, "m@teste.com")
    trip = await iniciar(client, motorista, PONTO_CENTRO)
    chegada = (await client.post(f"{API}/trips/{trip['id']}/arrive", headers=motorista)).json()
    assert chegada["status"] == "arrived" and chegada["arrived_at"]
    # Simula que ele chegou há 40 minutos e só respondeu agora (ex.: pela notificação).
    await db.execute(text("UPDATE trips SET arrived_at = now() - interval '40 minutes'"))
    await db.commit()
    await feedback(client, motorista, trip["id"], True)
    registro = (await client.get(f"{API}/parking-records/me", headers=motorista)).json()[0]
    atraso = (await db.execute(text("SELECT extract(epoch FROM now() - recorded_at) FROM parking_records"))).scalar()
    assert 39 * 60 < atraso < 41 * 60 and registro["origin"] == "trip"


async def test_prazo_do_feedback_expira(client, city, db):
    motorista = await make_user(client, "m@teste.com")
    trip = await iniciar(client, motorista, PONTO_CENTRO)
    await db.execute(text("UPDATE trips SET started_at = now() - interval '4 hours'"))
    await db.commit()
    r = await feedback(client, motorista, trip["id"], True)
    assert r.status_code == 409 and "expirou" in r.json()["detail"]
    assert (await client.get(f"{API}/trips/current", headers=motorista)).json() is None


async def test_nova_viagem_cancela_a_anterior_e_viagem_atual(client, city):
    motorista = await make_user(client, "m@teste.com")
    primeira = await iniciar(client, motorista, PONTO_CENTRO)
    segunda = await iniciar(client, motorista, PONTO_PIONEIROS)
    atual = (await client.get(f"{API}/trips/current", headers=motorista)).json()
    assert atual["id"] == segunda["id"]
    viagens = {t["id"]: t["status"] for t in (await client.get(f"{API}/trips/me", headers=motorista)).json()}
    assert viagens == {primeira["id"]: "cancelled", segunda["id"]: "active"}
    assert (await client.post(f"{API}/trips/{segunda['id']}/cancel", headers=motorista)).json()["status"] == "cancelled"
    assert (await feedback(client, motorista, segunda["id"], True)).status_code == 409


async def test_viagem_de_outro_usuario_nao_e_acessivel(client, city):
    dono = await make_user(client, "dono@teste.com")
    trip = await iniciar(client, dono, PONTO_CENTRO)
    intruso = await make_user(client, "intruso@teste.com")
    assert (await feedback(client, intruso, trip["id"], True)).status_code == 404


# ---------- Progresso (incentivos) ----------

async def test_pontos_conquistas_e_motoristas_ajudados(client, city):
    eu = await make_user(client, "eu@teste.com")
    # Feedback de viagem (10) + 3 espontâneas na mesma região e hora (5, uma vez só).
    trip = await iniciar(client, eu, PONTO_CENTRO)
    await feedback(client, eu, trip["id"], True)
    for _ in range(3):
        await client.post(f"{API}/parking-records", json={**PONTO_CENTRO, "found_spot": True}, headers=eu)
    # Espontânea em outra região: +5.
    await client.post(f"{API}/parking-records", json={**PONTO_PIONEIROS, "found_spot": False}, headers=eu)

    # Dois outros motoristas consultam o Centro depois (foram "ajudados"); um vai a Pioneiros.
    for email, ponto in (("a@teste.com", PONTO_CENTRO), ("b@teste.com", PONTO_CENTRO), ("c@teste.com", PONTO_PIONEIROS)):
        await iniciar(client, await make_user(client, email), ponto)
    # Minha própria viagem nova não conta como ajuda.
    await iniciar(client, eu, PONTO_CENTRO)

    p = (await client.get(f"{API}/users/me/progress", headers=eu)).json()
    assert p["points"] == 20
    assert (p["contributions"], p["trip_feedbacks"]) == (5, 1)
    assert p["level"] == "Iniciante" and p["next_level"] == "Colaborador"
    assert p["streak_days"] == 1
    assert p["helped_drivers"] == 3 and p["helped_drivers_today"] == 3
    badges = {b["code"]: b for b in p["badges"]}
    assert badges["primeira_contribuicao"]["achieved"] is True
    assert badges["guardiao_regiao"]["title"] == "Guardião de Centro"
    assert badges["guardiao_regiao"]["current"] == 4


# ---------- Avaliação das previsões ----------

async def test_avaliacao_das_previsoes(client, admin, city):
    for i in range(5):  # Centro em "alta" (0,80)
        await client.post(f"{API}/parking-records", json={**PONTO_CENTRO, "found_spot": i < 4},
                          headers=await make_user(client, f"c{i}@teste.com"))
    a = await make_user(client, "va@teste.com")
    b = await make_user(client, "vb@teste.com")
    c = await make_user(client, "vc@teste.com")
    t1 = await iniciar(client, a, PONTO_CENTRO)     # mostrou 0,80 -> conseguiu
    t2 = await iniciar(client, b, PONTO_CENTRO)     # mostrou 0,80 -> não conseguiu
    t3 = await iniciar(client, c, PONTO_PIONEIROS)  # insuficiente -> conseguiu
    assert t1["shown_index"] == 0.8
    await feedback(client, a, t1["id"], True)
    await feedback(client, b, t2["id"], False)
    await feedback(client, c, t3["id"], True)
    await iniciar(client, await make_user(client, "sem-feedback@teste.com"), PONTO_CENTRO)

    ev = (await client.get(f"{API}/cities/{city['id']}/prediction-evaluation", headers=admin)).json()
    assert ev["trips_total"] == 4 and ev["trips_with_feedback"] == 3
    assert ev["feedback_rate"] == pytest.approx(0.75)
    assert ev["brier_trips"] == 2
    assert ev["brier_score"] == pytest.approx(((0.8 - 1) ** 2 + (0.8 - 0) ** 2) / 2)
    por_nivel = {n["shown_level"]: n for n in ev["by_level"]}
    assert por_nivel["high"]["trips_with_feedback"] == 2 and por_nivel["high"]["success_rate"] == 0.5
    assert por_nivel["insufficient"]["found_spot"] == 1


# ---------- Geocodificação ----------

async def test_busca_de_destino_exige_login_e_usa_o_proxy(client, city):
    fake = NominatimClient(
        base_url="https://nominatim.test",
        min_interval_s=0,
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json=[
            {"display_name": "Rua A, Centro, Ouro Branco, MG, Brasil", "lat": "-20.52", "lon": "-43.69"}
        ])),
    )
    app.dependency_overrides[get_geocoder] = lambda: fake
    assert (await client.get(f"{API}/geocode/search", params={"q": "rua a"})).status_code == 401
    headers = await make_user(client, "m@teste.com")
    r = await client.get(f"{API}/geocode/search", params={"q": "rua a", "city_id": city["id"]}, headers=headers)
    assert r.status_code == 200 and r.json()[0]["label"] == "Rua A, Centro, Ouro Branco"
    assert (await client.get(f"{API}/geocode/search", params={"q": "ab"}, headers=headers)).status_code == 422
