"""Testes de integração: API + PostgreSQL/PostGIS (Seção 4.11 do TCC I)."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from tests.integration.conftest import PONTO_CENTRO, PONTO_FORA, PONTO_PIONEIROS, make_user

API = "/api/v1"


async def contribuir(client, headers, ponto, found_spot):
    r = await client.post(f"{API}/parking-records", json={**ponto, "found_spot": found_spot}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def nivel(collection, regiao):
    return next(f["properties"] for f in collection["features"] if f["properties"]["region_name"] == regiao)


# ---------- Autenticação ----------

async def test_cadastro_login_e_perfil(client):
    headers = await make_user(client, "Lucas@Exemplo.com")
    r = await client.get(f"{API}/users/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "lucas@exemplo.com"
    assert r.json()["role"] == "user"


async def test_email_duplicado(client):
    await make_user(client, "dup@teste.com")
    r = await client.post(
        f"{API}/auth/register",
        json={"name": "Outro", "email": "DUP@teste.com", "password": "12345678", "accept_privacy": True},
    )
    assert r.status_code == 409


async def test_login_com_senha_errada(client):
    await make_user(client, "a@teste.com")
    r = await client.post(f"{API}/auth/login", data={"username": "a@teste.com", "password": "errada123"})
    assert r.status_code == 401


async def test_usuario_desativado_nao_acessa(client, admin):
    headers = await make_user(client, "b@teste.com")
    me = (await client.get(f"{API}/users/me", headers=headers)).json()
    r = await client.patch(f"{API}/users/{me['id']}", json={"is_active": False}, headers=admin)
    assert r.status_code == 200
    assert (await client.get(f"{API}/users/me", headers=headers)).status_code == 401


# ---------- Permissões ----------

async def test_usuario_comum_nao_gerencia_cidades(client):
    headers = await make_user(client, "comum@teste.com")
    r = await client.post(f"{API}/cities", json={"name": "X", "state": "MG", "latitude": 0, "longitude": 0}, headers=headers)
    assert r.status_code == 403
    assert (await client.get(f"{API}/users", headers=headers)).status_code == 403


async def test_cidade_duplicada(client, admin, city):
    r = await client.post(
        f"{API}/cities", json={"name": "Ouro Branco", "state": "MG", "latitude": 0, "longitude": 0}, headers=admin
    )
    assert r.status_code == 409


# ---------- Regiões e associação espacial ----------

async def test_regioes_em_geojson(client, city):
    r = await client.get(f"{API}/cities/{city['id']}/regions")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert {f["properties"]["name"] for f in fc["features"]} == {"Centro", "Pioneiros"}
    assert all(f["geometry"]["type"] == "MultiPolygon" for f in fc["features"])


async def test_localizar_regiao_por_ponto(client, city):
    r = await client.get(f"{API}/regions/locate", params=PONTO_PIONEIROS)
    assert r.status_code == 200 and r.json()["name"] == "Pioneiros"
    assert (await client.get(f"{API}/regions/locate", params=PONTO_FORA)).status_code == 404


async def test_contribuicao_associada_a_regiao(client, city):
    headers = await make_user(client, "u@teste.com")
    rec = await contribuir(client, headers, PONTO_CENTRO, True)
    assert rec["region_name"] == "Centro"
    assert rec["city_id"] == city["id"]
    assert rec["latitude"] == PONTO_CENTRO["latitude"]


async def test_contribuicao_fora_de_regiao_e_guardada_sem_regiao(client, city):
    headers = await make_user(client, "u@teste.com")
    rec = await contribuir(client, headers, PONTO_FORA, False)
    assert rec["region_id"] is None
    historico = (await client.get(f"{API}/parking-records/me", headers=headers)).json()
    assert len(historico) == 1 and historico[0]["region_id"] is None


# ---------- Classificação ----------

async def test_classificacao_alta_media_baixa_e_insuficiente(client, city):
    usuarios = [await make_user(client, f"u{i}@teste.com") for i in range(10)]
    # Centro: 4 sim, 1 não -> ID 0,80 -> alta
    for i, found in enumerate([True, True, True, True, False]):
        await contribuir(client, usuarios[i], PONTO_CENTRO, found)
    # Pioneiros: 2 sim, 3 não -> ID 0,40 -> média (limite inclusivo)
    for i, found in enumerate([True, True, False, False, False]):
        await contribuir(client, usuarios[5 + i], PONTO_PIONEIROS, found)

    fc = (await client.get(f"{API}/cities/{city['id']}/availability")).json()
    centro, pioneiros = nivel(fc, "Centro"), nivel(fc, "Pioneiros")
    assert (centro["level"], centro["availability_index"], centro["total"]) == ("high", 0.8, 5)
    assert (pioneiros["level"], pioneiros["availability_index"]) == ("medium", 0.4)
    assert fc["window_minutes"] == 60 and fc["min_contributions"] == 5

    # Mais um "não" em Pioneiros (usuário novo): 2/6 = 0,33 -> baixa
    await contribuir(client, await make_user(client, "extra@teste.com"), PONTO_PIONEIROS, False)
    fc = (await client.get(f"{API}/cities/{city['id']}/availability")).json()
    assert nivel(fc, "Pioneiros")["level"] == "low"


async def test_menos_de_cinco_contribuicoes_e_insuficiente(client, city):
    for i in range(4):
        await contribuir(client, await make_user(client, f"u{i}@teste.com"), PONTO_CENTRO, True)
    fc = (await client.get(f"{API}/cities/{city['id']}/availability")).json()
    assert nivel(fc, "Centro")["level"] == "insufficient"
    assert nivel(fc, "Pioneiros")["total"] == 0


async def test_um_voto_por_usuario_por_regiao(client, city):
    headers = await make_user(client, "insistente@teste.com")
    for _ in range(6):
        await contribuir(client, headers, PONTO_CENTRO, False)
    await contribuir(client, headers, PONTO_CENTRO, True)  # vale o mais recente
    props = nivel((await client.get(f"{API}/cities/{city['id']}/availability")).json(), "Centro")
    assert (props["total"], props["found_count"], props["level"]) == (1, 1, "insufficient")


async def test_janela_temporal_ignora_registros_antigos(client, city, db):
    for i in range(5):
        await contribuir(client, await make_user(client, f"u{i}@teste.com"), PONTO_CENTRO, True)
    await db.execute(text("UPDATE parking_records SET recorded_at = now() - interval '2 hours'"))
    await db.commit()

    fc = (await client.get(f"{API}/cities/{city['id']}/availability")).json()
    assert nivel(fc, "Centro")["total"] == 0
    # Janela ampliada (calibração) volta a enxergá-los.
    fc = (await client.get(f"{API}/cities/{city['id']}/availability", params={"window_minutes": 180})).json()
    assert nivel(fc, "Centro")["level"] == "high"
    # Reconstrução de um instante passado (validação por amostragem).
    as_of = (datetime.now(timezone.utc) - timedelta(minutes=90)).isoformat()
    fc = (await client.get(f"{API}/cities/{city['id']}/availability", params={"as_of": as_of})).json()
    assert nivel(fc, "Centro")["total"] == 5


async def test_parametros_de_calibracao_invalidos(client, city):
    r = await client.get(
        f"{API}/cities/{city['id']}/availability", params={"high_threshold": 0.3, "medium_threshold": 0.5}
    )
    assert r.status_code == 422


async def test_disponibilidade_de_uma_regiao(client, city):
    regioes = (await client.get(f"{API}/cities/{city['id']}/regions")).json()["features"]
    centro_id = next(f["properties"]["id"] for f in regioes if f["properties"]["name"] == "Centro")
    r = await client.get(f"{API}/regions/{centro_id}/availability")
    assert r.status_code == 200
    assert r.json()["properties"]["region_name"] == "Centro"


# ---------- Histórico, registros e estatísticas ----------

async def test_historico_mostra_so_os_proprios_registros(client, city):
    a, b = await make_user(client, "a@teste.com"), await make_user(client, "b@teste.com")
    await contribuir(client, a, PONTO_CENTRO, True)
    await contribuir(client, b, PONTO_CENTRO, False)
    await contribuir(client, b, PONTO_PIONEIROS, True)
    assert len((await client.get(f"{API}/parking-records/me", headers=a)).json()) == 1
    assert len((await client.get(f"{API}/parking-records/me", headers=b)).json()) == 2


async def test_admin_lista_registros_e_estatisticas(client, admin, city):
    headers = await make_user(client, "a@teste.com")
    await contribuir(client, headers, PONTO_CENTRO, True)
    await contribuir(client, headers, PONTO_PIONEIROS, False)
    await contribuir(client, headers, PONTO_FORA, True)

    registros = (await client.get(f"{API}/parking-records", params={"city_id": city["id"]}, headers=admin)).json()
    assert len(registros) == 2 and all(r["user_id"] is not None for r in registros)

    stats = (await client.get(f"{API}/cities/{city['id']}/statistics", headers=admin)).json()
    assert stats["total_records"] == 2
    assert stats["records_last_24h"] == 2
    assert stats["contributors"] == 1
    assert {r["region_name"]: r["total_records"] for r in stats["per_region"]} == {"Centro": 1, "Pioneiros": 1}

    assert (await client.get(f"{API}/cities/{city['id']}/statistics", headers=headers)).status_code == 403


async def test_excluir_cidade_remove_regioes(client, admin, city):
    r = await client.delete(f"{API}/cities/{city['id']}", headers=admin)
    assert r.status_code == 204
    assert (await client.get(f"{API}/cities/{city['id']}/regions")).status_code == 404


async def test_disponibilidade_sem_geometria(client, city):
    """O app baixa os polígonos uma vez e depois atualiza só os níveis (resposta leve)."""
    com = (await client.get(f"{API}/cities/{city['id']}/availability")).json()
    sem = (await client.get(f"{API}/cities/{city['id']}/availability", params={"geometry": "false"})).json()
    assert all(f["geometry"] is not None for f in com["features"])
    assert all(f["geometry"] is None for f in sem["features"])
    assert [f["properties"]["region_name"] for f in sem["features"]] == [
        f["properties"]["region_name"] for f in com["features"]
    ]
