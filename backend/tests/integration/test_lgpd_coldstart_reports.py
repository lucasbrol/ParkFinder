"""Integração: LGPD, favoritos e recentes, estimativa em cascata, calendário e reportes."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import settings
from app.services.privacy_service import apply_retention
from tests.integration.conftest import PONTO_CENTRO, PONTO_FORA, PONTO_PIONEIROS, make_user

API = "/api/v1"
SENHA = "senha-forte-123"


async def contribuir(client, headers, ponto, found=True):
    r = await client.post(f"{API}/parking-records", json={**ponto, "found_spot": found}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def regiao(fc, nome):
    return next(f["properties"] for f in fc["features"] if f["properties"]["region_name"] == nome)


# ---------- LGPD ----------

async def test_cadastro_exige_aceite_da_politica(client):
    r = await client.post(f"{API}/auth/register", json={"name": "Sem", "email": "sem@teste.com", "password": SENHA})
    assert r.status_code == 422 and "Política de Privacidade" in r.json()["detail"]

    politica = (await client.get(f"{API}/legal/privacy")).json()
    assert politica["version"] == settings.PRIVACY_POLICY_VERSION
    assert politica["retention_days"] == 90 and len(politica["sections"]) >= 6

    headers = await make_user(client, "com@teste.com")
    me = (await client.get(f"{API}/users/me", headers=headers)).json()
    assert me["privacy_policy_version"] == settings.PRIVACY_POLICY_VERSION and me["privacy_accepted_at"]


async def test_novo_aceite_quando_a_politica_muda(client, monkeypatch):
    headers = await make_user(client, "v@teste.com")
    monkeypatch.setattr(settings, "PRIVACY_POLICY_VERSION", "2027-01-01")
    r = await client.post(f"{API}/users/me/consent", json={"version": "2026-12-01"}, headers=headers)
    assert r.status_code == 409  # versão antiga não vale
    r = await client.post(f"{API}/users/me/consent", json={"version": "2027-01-01"}, headers=headers)
    assert r.status_code == 200 and r.json()["privacy_policy_version"] == "2027-01-01"


async def test_exportar_meus_dados(client, city):
    headers = await make_user(client, "exp@teste.com")
    await contribuir(client, headers, PONTO_CENTRO)
    await client.post(f"{API}/trips", json={**PONTO_PIONEIROS, "label": "Padaria"}, headers=headers)
    await client.post(f"{API}/users/me/places", json={"kind": "home", **PONTO_CENTRO}, headers=headers)

    dados = (await client.get(f"{API}/users/me/export", headers=headers)).json()
    assert dados["user"]["email"] == "exp@teste.com"
    assert len(dados["parking_records"]) == 1 and len(dados["trips"]) == 1 and len(dados["saved_places"]) == 1
    assert "password_hash" not in str(dados) and "user_id" not in dados["parking_records"][0]


async def test_excluir_conta_anonimiza_e_mantem_estatistica(client, city, db):
    headers = await make_user(client, "sai@teste.com")
    rec = await contribuir(client, headers, {"latitude": -20.52512, "longitude": -43.69538})
    await client.post(f"{API}/users/me/places", json={"kind": "work", **PONTO_CENTRO}, headers=headers)

    r = await client.request("DELETE", f"{API}/users/me", json={"password": "errada"}, headers=headers)
    assert r.status_code == 401
    r = await client.request("DELETE", f"{API}/users/me", json={"password": SENHA}, headers=headers)
    assert r.status_code == 204

    row = (await db.execute(text(
        "SELECT user_id, anonymized_at, region_id, ST_X(location), ST_Y(location) FROM parking_records WHERE id=:i"
    ), {"i": rec["id"]})).one()
    assert row[0] is None and row[1] is not None and row[2] is not None  # continua na região
    for coord in (row[3], row[4]):  # arredondado na grade de 0,001°
        assert abs(coord * 1000 - round(coord * 1000)) < 1e-6
    assert (row[3], row[4]) != (-43.69538, -20.52512)
    assert (await db.execute(text("SELECT count(*) FROM saved_places"))).scalar() == 0
    r = await client.post(f"{API}/auth/login", data={"username": "sai@teste.com", "password": SENHA})
    assert r.status_code == 401


async def test_retencao_de_90_dias(client, city, engine, db):
    headers = await make_user(client, "ret@teste.com")
    antigo = await contribuir(client, headers, PONTO_CENTRO)
    recente = await contribuir(client, headers, PONTO_PIONEIROS)
    await db.execute(text("UPDATE parking_records SET recorded_at = now() - interval '91 days' WHERE id = :i"),
                     {"i": antigo["id"]})
    await db.commit()

    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        counts = await apply_retention(session)
        assert counts["parking_records"] == 1
        assert (await apply_retention(session))["parking_records"] == 0  # idempotente

    rows = dict((await db.execute(text("SELECT id, user_id FROM parking_records"))).all())
    assert rows[antigo["id"]] is None and rows[recente["id"]] is not None


# ---------- Favoritos e recentes ----------

async def test_favoritos(client):
    headers = await make_user(client, "fav@teste.com")
    await client.post(f"{API}/users/me/places", json={"kind": "home", "label": "Rua A", **PONTO_CENTRO},
                      headers=headers)
    await client.post(f"{API}/users/me/places", json={"kind": "home", "label": "Rua B", **PONTO_PIONEIROS},
                      headers=headers)  # nova Casa substitui a anterior
    r = await client.post(f"{API}/users/me/places", json={"kind": "other", **PONTO_CENTRO}, headers=headers)
    assert r.status_code == 409  # "outro" precisa de nome
    academia = (await client.post(f"{API}/users/me/places", json={"kind": "other", "name": "Academia",
                                                                   **PONTO_CENTRO}, headers=headers)).json()
    lugares = (await client.get(f"{API}/users/me/places", headers=headers)).json()
    assert [(p["name"], p["label"]) for p in lugares] == [("Casa", "Rua B"), ("Academia", None)]

    outro = await make_user(client, "outro@teste.com")
    assert (await client.delete(f"{API}/users/me/places/{academia['id']}", headers=outro)).status_code == 404
    assert (await client.delete(f"{API}/users/me/places/{academia['id']}", headers=headers)).status_code == 204


async def test_destinos_recentes_e_limpar_historico(client, city):
    headers = await make_user(client, "rec@teste.com")
    for ponto, label in ((PONTO_CENTRO, "Banco"), (PONTO_PIONEIROS, "Escola"), (PONTO_CENTRO, "Banco")):
        await client.post(f"{API}/trips", json={**ponto, "label": label}, headers=headers)
    recentes = (await client.get(f"{API}/users/me/recent-destinations", headers=headers)).json()
    assert [r["label"] for r in recentes] == ["Banco", "Escola"]  # sem repetir, o mais recente primeiro

    r = await client.delete(f"{API}/users/me/recent-destinations", headers=headers)
    assert r.json()["trips_anonymized"] == 2  # a viagem em andamento fica
    recentes = (await client.get(f"{API}/users/me/recent-destinations", headers=headers)).json()
    assert [r["label"] for r in recentes] == ["Banco"]


# ---------- Cascata ----------

POLO = {"type": "Polygon", "coordinates": [[[-43.700, -20.530], [-43.695, -20.530], [-43.695, -20.525],
                                            [-43.700, -20.525], [-43.700, -20.530]]]}
PONTO_CENTRO_FORA_DO_POLO = {"latitude": -20.522, "longitude": -43.692}


async def criar_polo(client, admin, city):
    regioes = (await client.get(f"{API}/cities/{city['id']}/regions")).json()["features"]
    centro_id = next(f["properties"]["id"] for f in regioes if f["properties"]["name"] == "Centro")
    r = await client.post(f"{API}/cities/{city['id']}/regions", json={
        "name": "Centro · Escola", "geometry": POLO, "kind": "polo", "parent_id": centro_id}, headers=admin)
    assert r.status_code == 201, r.text
    assert r.json()["parent_id"] == centro_id
    return r.json()


async def test_polo_sem_dados_usa_o_bairro(client, admin, city):
    await criar_polo(client, admin, city)
    for i, found in enumerate([True, True, True, False, True]):
        await contribuir(client, await make_user(client, f"b{i}@teste.com"), PONTO_CENTRO_FORA_DO_POLO, found)

    cascata = (await client.get(f"{API}/cities/{city['id']}/availability", params={"model": "cascade"})).json()
    polo = regiao(cascata, "Centro · Escola")
    assert polo["source"] == "live_area" and polo["level"] == "high" and polo["total"] == 0
    assert polo["baseline_level"] == "insufficient"
    assert regiao(cascata, "Centro")["source"] == "live_zone"
    assert regiao(cascata, "Pioneiros")["source"] == "none"  # sem bairro com polos, sem histórico

    base = (await client.get(f"{API}/cities/{city['id']}/availability", params={"model": "baseline"})).json()
    assert regiao(base, "Centro · Escola")["level"] == "insufficient"


async def _historico(db, quando: datetime, n: int, found: bool, ponto=PONTO_PIONEIROS):
    """Contribuições anônimas no passado (user_id nulo: cada uma conta como uma pessoa)."""
    for _ in range(n):
        await db.execute(text(
            "INSERT INTO parking_records (region_id, found_spot, location, origin, recorded_at) "
            "SELECT r.id, :f, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326), 'spontaneous', :t "
            "FROM regions r WHERE ST_Contains(r.geometry, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326))"
        ), {"f": found, "lat": ponto["latitude"], "lon": ponto["longitude"], "t": quando})
    await db.commit()


async def test_historico_do_mesmo_tipo_de_dia(client, admin, city, db):
    # Terça, 01/12/2026, 15h em Brasília; histórico de terças anteriores no mesmo horário.
    agora = datetime(2026, 12, 1, 18, 0, tzinfo=timezone.utc)
    await _historico(db, agora - timedelta(days=7), 6, True)
    await _historico(db, agora - timedelta(days=14, minutes=30), 2, False)
    await _historico(db, agora - timedelta(days=3), 10, False)  # sábado: outro tipo de dia, não entra
    await _historico(db, agora - timedelta(days=7, hours=5), 10, False)  # terça, mas 10h: fora do horário

    params = {"model": "cascade", "as_of": agora.isoformat()}
    fc = (await client.get(f"{API}/cities/{city['id']}/availability", params=params)).json()
    assert fc["day_type"] == "weekday" and fc["local_hour"] == 15
    pio = regiao(fc, "Pioneiros")
    assert pio["source"] == "history" and pio["history_total"] == 8 and pio["confidence"] == "low"
    assert abs(pio["availability_index"] - 7 / 10) < 1e-9  # Laplace: (6 + 1) / (8 + 2)

    # Se a terça vira feriado municipal, compara com domingos/feriados (não há): poucos dados.
    r = await client.post(f"{API}/cities/{city['id']}/special-days", json={
        "kind": "holiday", "name": "Feriado de teste", "start_date": "2026-12-01"}, headers=admin)
    assert r.status_code == 201
    from app.services.availability_service import clear_history_cache
    clear_history_cache()
    fc = (await client.get(f"{API}/cities/{city['id']}/availability", params=params)).json()
    assert fc["day_type"] == "sunday_holiday" and fc["holiday_name"] == "Feriado de teste"
    assert regiao(fc, "Pioneiros")["source"] == "none"


async def test_viagem_registra_previsao_e_linha_de_base(client, admin, city, db, monkeypatch):
    monkeypatch.setattr(settings, "AVAILABILITY_MODEL", "cascade")
    await criar_polo(client, admin, city)
    for i in range(5):
        await contribuir(client, await make_user(client, f"p{i}@teste.com"), PONTO_CENTRO_FORA_DO_POLO, True)

    headers = await make_user(client, "motorista@teste.com")
    polo_ponto = {"latitude": -20.528, "longitude": -43.698}
    trip = (await client.post(f"{API}/trips", json={**polo_ponto, "label": "Escola"}, headers=headers)).json()
    assert trip["shown_source"] == "live_area" and trip["shown_level"] == "high"

    pred = (await db.execute(text(
        "SELECT source, model_version, availability_level, confidence FROM predictions WHERE trip_id = :t"
    ), {"t": trip["id"]})).one()
    assert pred == ("live_area", "cascade-v1", "high", 0.6)
    base = (await db.execute(text("SELECT baseline_level FROM trips WHERE id = :t"), {"t": trip["id"]})).scalar()
    assert base == "insufficient"

    await client.post(f"{API}/trips/{trip['id']}/feedback", json={"found_spot": True}, headers=headers)
    ev = (await client.get(f"{API}/cities/{city['id']}/prediction-evaluation", headers=admin)).json()
    assert ev["comparison"]["covered_only_by_shown"] == 1 and ev["comparison"]["paired_trips"] == 0
    assert {s["source"]: s["trips_with_feedback"] for s in ev["by_source"]} == {"live_area": 1}


# ---------- Reportes ----------

async def test_reportar_confirmar_e_encerrar(client, city):
    autor = await make_user(client, "autor@teste.com")
    r = await client.post(f"{API}/reports", json={"kind": "road_closed", **PONTO_FORA}, headers=autor)
    assert r.status_code == 422  # fora das regiões

    rep = (await client.post(f"{API}/reports", json={"kind": "event", "note": "Feira", **PONTO_CENTRO},
                             headers=autor)).json()
    assert rep["mine"] and rep["merged"] is False and rep["confirmations"] == 0

    a, b, c = [await make_user(client, f"{n}@teste.com") for n in "abc"]
    # Mesmo tipo a menos de 150 m: vira confirmação, não duplica.
    perto = {"latitude": PONTO_CENTRO["latitude"] + 0.0005, "longitude": PONTO_CENTRO["longitude"]}
    dup = (await client.post(f"{API}/reports", json={"kind": "event", **perto}, headers=a)).json()
    assert dup["id"] == rep["id"] and dup["merged"] and dup["confirmations"] == 1 and dup["my_vote"] is True

    assert (await client.post(f"{API}/reports/{rep['id']}/vote", json={"still_there": True},
                              headers=autor)).status_code == 409  # não vota no próprio
    assert (await client.post(f"{API}/reports/{rep['id']}/vote", json={"still_there": True},
                              headers=a)).status_code == 409  # já confirmou

    ativos = (await client.get(f"{API}/cities/{city['id']}/reports", headers=b)).json()
    assert [x["kind"] for x in ativos] == ["event"]
    fc = (await client.get(f"{API}/cities/{city['id']}/availability", params={"model": "cascade"})).json()
    assert regiao(fc, "Centro")["alerts"] == {"event": 1}

    # Um "não" ainda não encerra; dois "não" contra um "sim" encerram.
    r = await client.post(f"{API}/reports/{rep['id']}/vote", json={"still_there": False}, headers=b)
    assert len((await client.get(f"{API}/cities/{city['id']}/reports", headers=b)).json()) == 1
    r = await client.post(f"{API}/reports/{rep['id']}/vote", json={"still_there": False}, headers=c)
    assert r.json()["denials"] == 2
    ativos = (await client.get(f"{API}/cities/{city['id']}/reports", headers=b)).json()
    assert ativos == []  # 2 "não" > 1 "sim": encerrado


async def test_evento_reduz_a_chance_na_cascata(client, city):
    for i in range(5):
        await contribuir(client, await make_user(client, f"e{i}@teste.com"), PONTO_CENTRO, True)
    antes = regiao((await client.get(f"{API}/cities/{city['id']}/availability",
                                      params={"model": "cascade"})).json(), "Centro")
    autor = await make_user(client, "rep@teste.com")
    await client.post(f"{API}/reports", json={"kind": "event", **PONTO_CENTRO}, headers=autor)
    depois = regiao((await client.get(f"{API}/cities/{city['id']}/availability",
                                       params={"model": "cascade"})).json(), "Centro")
    assert abs(depois["availability_index"] - antes["availability_index"] * 0.8) < 1e-6
    assert depois["adjusted_by_reports"] and depois["baseline_index"] == 1.0

    autor_rep = (await client.get(f"{API}/cities/{city['id']}/reports", headers=autor)).json()[0]
    assert (await client.delete(f"{API}/reports/{autor_rep['id']}", headers=autor)).status_code == 204
    assert (await client.get(f"{API}/cities/{city['id']}/reports", headers=autor)).json() == []
