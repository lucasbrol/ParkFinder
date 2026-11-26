# ParkFinder: back-end (FastAPI + PostGIS)

API REST do ParkFinder. Ela recebe as contribuições dos motoristas ("encontrei vaga?" sim/não + GPS), associa cada uma à região urbana por operação espacial (`ST_Contains`) e classifica a disponibilidade de cada região numa janela temporal recente (Seção 4.6 do TCC I).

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
| POST | `/parking-records` | usuário | Registrar ocorrência de vaga |
| GET | `/parking-records/me` | usuário | Consultar histórico |
| GET | `/cities` · `/cities/{id}/regions` | público | Consultar mapa (GeoJSON) |
| GET | `/cities/{id}/availability` | público | Consultar disponibilidade (GeoJSON + classificação) |
| GET | `/regions/locate?latitude=&longitude=` | público | Região onde o usuário está |
| GET | `/regions/{id}/availability` | público | Disponibilidade de uma região |
| GET/PATCH | `/users` · `/users/{id}` | admin | Gerenciar usuários |
| POST/PATCH/DELETE | `/cities…` · `/cities/{id}/regions` · `/regions/{id}` | admin | Gerenciar cidades monitoradas |
| GET | `/parking-records` | admin | Visualizar registros |
| GET | `/cities/{id}/statistics` | admin | Visualizar estatísticas |

`/availability` aceita `window_minutes`, `min_contributions`, `high_threshold` e `medium_threshold` para a **calibração** (Seção 4.12). Também aceita `as_of`, que reconstrói a classificação de um instante passado e serve para comparar com as observações presenciais.

### Regras da classificação
- `ID = N_sim / (N_sim + N_não)` dentro da janela (padrão: 60 min).
- Classes: alta (ID ≥ 0,70), média (0,40 ≤ ID < 0,70), baixa (ID < 0,40). Com menos de 5 contribuições, a região fica como `insufficient`.
- Cada usuário conta **uma vez por região** na janela; vale a contribuição mais recente.
- Pontos fora de qualquer região são guardados com `region_id = null`.
- Data e hora vêm do servidor, não do aparelho.

## Como rodar (Docker)
Na raiz do repositório:
```bash
docker compose up -d --build
# Regiões de Ouro Branco (5 do estudo de caso):
docker compose exec backend python -m app.cli.seed_regions /data/regioes/ouro_branco_bairros_voronoi.geojson --city "Ouro Branco" --state MG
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
