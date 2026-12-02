# ParkFinder: back-end (FastAPI + PostGIS)

API REST do ParkFinder. Fluxo principal do app:

1. O motorista escolhe **para onde vai** (busca de endereço ou toque no mapa).
2. A API devolve a **chance de estacionar** na região do destino e os **estacionamentos** próximos, inclusive os pagos.
3. Ao chegar, o motorista responde se **conseguiu estacionar**. A resposta vira uma contribuição que alimenta o índice da região.

Cada contribuição é associada à região por operação espacial (`ST_Contains`). A disponibilidade é classificada numa janela temporal recente (Seção 4.6 do TCC I). Cada viagem guarda a chance mostrada, o que permite avaliar as previsões com o resultado real.

## Pilha
- **FastAPI + Pydantic**: API e documentação automática (Swagger em `/docs`)
- **SQLAlchemy 2 (assíncrono) + asyncpg + GeoAlchemy2**: acesso ao banco
- **PostgreSQL + PostGIS**: persistência e operações espaciais, com índices GiST
- **Alembic**: migrações do esquema
- **PyJWT + bcrypt**: autenticação por token e hash de senhas
- **pytest**: testes unitários e de integração

## Estrutura (camadas)
```
app/
├── main.py              # cria a API, registra rotas e trata erros de domínio
├── core/                # configurações (.env) e segurança (JWT, bcrypt)
├── db/                  # base declarativa e sessão assíncrona
├── models/              # entidades: User, City, Region, ParkingRecord, Prediction, Statistics
├── schemas/             # contratos de entrada/saída (Pydantic, GeoJSON)
├── repositories/        # acesso a dados e consultas espaciais
├── services/            # regras de negócio (classificação, registro, autenticação)
├── api/                 # dependências (deps.py) e rotas REST (routes/)
└── cli/                 # comandos: carga de regiões e criação de administrador
```

## Rotas principais (`/api/v1`)
| Método | Rota | Quem | Caso de uso |
|---|---|---|---|
| POST | `/auth/register` | público | Cadastrar-se |
| POST | `/auth/login` | público | Fazer login (OAuth2 form: `username`=e-mail) |
| GET | `/users/me` | usuário | Perfil |
| GET | `/geocode/search?q=` · `/geocode/reverse` | usuário | "Para onde você vai?" (proxy do Nominatim) |
| POST | `/trips` | usuário | Iniciar viagem: chance no destino + estacionamentos próximos |
| GET | `/trips/current` · `/trips/me` | usuário | Viagem em andamento e histórico de viagens |
| POST | `/trips/{id}/arrive` · `/trips/{id}/feedback` · `/trips/{id}/cancel` | usuário | Chegada, "conseguiu estacionar?" e cancelamento |
| GET | `/users/me/progress` | usuário | Pontos, nível, conquistas, sequência e motoristas ajudados |
| POST | `/parking-records` | usuário | Contribuição espontânea ("vagas aqui agora?") |
| GET | `/parking-records/me` | usuário | Consultar histórico |
| GET | `/cities` · `/cities/{id}/regions` | público | Consultar mapa (GeoJSON) |
| GET | `/cities/{id}/availability` | público | Consultar disponibilidade (GeoJSON + classificação) |
| GET | `/regions/locate?latitude=&longitude=` | público | Região onde o usuário está |
| GET | `/regions/{id}/availability` | público | Disponibilidade de uma região |
| GET | `/cities/{id}/parking-lots` · `/parking-lots/nearby` | público | Estacionamentos da cidade / perto de um ponto |
| POST/PATCH/DELETE | `/cities/{id}/parking-lots` · `/parking-lots/{id}` | admin | Gerenciar estacionamentos (levantamento de campo) |
| GET | `/cities/{id}/prediction-evaluation` | admin | Avaliação das previsões (sucesso por classe, Brier) |
| GET/PATCH | `/users` · `/users/{id}` | admin | Gerenciar usuários |
| POST/PATCH/DELETE | `/cities…` · `/cities/{id}/regions` · `/regions/{id}` | admin | Gerenciar cidades monitoradas |
| GET | `/parking-records` | admin | Visualizar registros |
| GET | `/cities/{id}/statistics` | admin | Visualizar estatísticas |
| GET | `/legal/privacy` | público | Política de Privacidade vigente (versionada) |
| POST | `/users/me/consent` | usuário | Aceitar a versão atual da política |
| GET | `/users/me/export` | usuário | Baixar todos os meus dados (LGPD, art. 18) |
| DELETE | `/users/me` | usuário | Excluir a conta (pede a senha; contribuições ficam anônimas) |
| GET/POST/DELETE | `/users/me/places` · `/users/me/places/{id}` | usuário | Favoritos (Casa, Trabalho, outros) |
| GET/DELETE | `/users/me/recent-destinations` | usuário | Destinos recentes / limpar histórico |
| POST | `/reports` · `/reports/{id}/vote` | usuário | Reportar algo / "ainda está aí?" |
| GET · DELETE | `/cities/{id}/reports` · `/reports/{id}` | usuário | Reportes ativos / encerrar o próprio |
| GET · POST · DELETE | `/cities/{id}/special-days` · `/special-days/{id}` | público · admin | Feriados municipais e férias escolares |

`/availability` aceita `window_minutes`, `min_contributions`, `high_threshold` e `medium_threshold` para a **calibração** (Seção 4.12). Também aceita `as_of`, que reconstrói a classificação de um instante passado e serve para comparar com as observações presenciais. `model=baseline` usa só o modelo do TCC I; `model=cascade` (padrão, `AVAILABILITY_MODEL`) usa a mitigação do cold start.

### Mitigação do cold start (`model=cascade`)
Agora na zona → agora no bairro (polo + bairro) → histórico das últimas 8 semanas no mesmo tipo de dia (útil, férias, sábado, domingo/feriado) e horário (±1 h) → poucos dados. Os votos têm peso pelo tempo (meia-vida de 30 min) e a estimativa é suavizada pelo histórico. Cada região informa a `source`, a `confidence` e o que a linha de base mostraria (`baseline_level`). Detalhes em `docs/FONTES.md`, seção 3.5.

### LGPD
O cadastro exige `accept_privacy: true`. Depois de `RETENTION_DAYS` (90), as posições são arredondadas (~110 m) e desvinculadas do usuário: a API faz isso ao subir e uma vez por dia. Para rodar na hora: `python -m app.cli.apply_retention`. Defina `PRIVACY_CONTACT` com o contato do responsável. O clima (Open-Meteo) é só registrado; desligue com `WEATHER_ENABLED=false`.

### Regras da classificação
- `ID = N_sim / (N_sim + N_não)` dentro da janela (padrão: 60 min).
- Classes: alta (ID ≥ 0,70), média (0,40 ≤ ID < 0,70), baixa (ID < 0,40). Com menos de 5 contribuições, a região fica como `insufficient`.
- Cada usuário conta **uma vez por região** na janela; vale a contribuição mais recente.
- Pontos fora de qualquer região são guardados com `region_id = null`.
- Data e hora vêm do servidor, não do aparelho. O feedback de viagem é datado na **chegada** e aceito por até 3 h.
- Pontos: 10 por feedback de viagem e 5 por contribuição espontânea, no máximo uma vez por região a cada hora.

### Geocodificação
A busca de destino passa pelo back-end, que respeita a [política do Nominatim](https://operations.osmfoundation.org/policies/nominatim/): 1 req/s, cache e busca só ao confirmar. **Defina `NOMINATIM_USER_AGENT` com um contato seu** (ex.: `ParkFinder-TCC/0.3 (seu-email@exemplo.com)`), como a política exige.

## Como rodar (Docker)
Na raiz do repositório:
```bash
docker compose up -d --build
# Zonas de Ouro Branco (cidade inteira: 30 de bairro + 24 polos de atração):
docker compose exec backend python -m app.cli.seed_regions /data/regioes/ouro_branco_zonas.geojson --city "Ouro Branco" --state MG --replace --prune
# Feriados municipais e férias escolares (preencha o CSV antes):
docker compose exec backend python -m app.cli.seed_calendar /data/calendario/ouro_branco.csv --city "Ouro Branco" --state MG
# Estacionamentos do OpenStreetMap (9 em Ouro Branco):
docker compose exec backend python -m app.cli.seed_parking_lots /data/raw/osm_ouro_branco_estacionamentos_2026-11-26.json --city "Ouro Branco" --state MG
# Administrador:
docker compose exec backend python -m app.cli.create_admin --email admin@example.com
```
Swagger: http://localhost:8000/docs

## Como rodar (sem Docker para a API)
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # ajuste DATABASE_URL
alembic upgrade head
uvicorn app.main:app --reload
```

## Testes
```bash
pytest                          # unitários (não precisam de banco)
# Integração (PostGIS do docker compose; o banco parkfinder_test é APAGADO e recriado):
set TEST_DATABASE_URL=postgresql+asyncpg://parkfinder:parkfinder@localhost:5432/parkfinder_test
pytest
```
