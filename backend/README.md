# Backend — Auxílio ao Estacionamento (FastAPI + PostGIS)

API REST que recebe medições de vagas (crowdsensing e satélite) e permite
consultá-las, inclusive por proximidade geográfica. Base inicial do TCC.

## Pilha
- **FastAPI** — API e documentação automática (Swagger em `/docs`)
- **SQLAlchemy 2.0 + GeoAlchemy2** — ORM com suporte geoespacial
- **PostgreSQL + PostGIS** — persistência e consultas espaciais
- **Alembic** — migrações de banco (versionamento do esquema)
- **Pydantic** — validação de dados
- **pytest** — testes automatizados

## Estrutura
```
backend/
├── app/
│   ├── main.py            # ponto de entrada da API
│   ├── core/config.py     # configurações (.env)
│   ├── db/                # base declarativa e sessão
│   ├── models/            # modelos (tabelas)
│   ├── schemas/           # validação/serialização (Pydantic)
│   └── api/               # rotas REST
├── alembic/               # migrações de banco
│   ├── env.py
│   └── versions/          # cada migração (0001_initial, ...)
├── tests/                 # testes (pytest)
├── alembic.ini
├── pytest.ini
├── requirements.txt
└── .env.example
```

## Como rodar

1. Tenha um PostgreSQL com PostGIS. Via Docker:
   ```bash
   docker run --name vagas-db -e POSTGRES_PASSWORD=postgres \
     -e POSTGRES_DB=vagas -p 5432:5432 -d postgis/postgis:16-3.4
   ```

2. Ambiente e dependências:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env   # ajuste DATABASE_URL se necessário
   ```

3. Aplique as migrações e suba a API:
   ```bash
   alembic upgrade head        # cria extensão PostGIS + tabelas
   uvicorn app.main:app --reload
   ```

4. Acesse a documentação interativa: http://localhost:8000/docs

## Migrações (Alembic)
- Aplicar todas as migrações: `alembic upgrade head`
- Ver o SQL sem aplicar (offline): `alembic upgrade head --sql`
- Após mudar um modelo, gerar nova migração:
  `alembic revision --autogenerate -m "descrição da mudança"`
- Desfazer a última: `alembic downgrade -1`

## Testes
```bash
pytest            # roda todos os testes
pytest -v         # detalhado
```
Os testes atuais (saúde da API e validação de schemas) não exigem banco.
Testes que tocam o banco devem usar um banco de teste dedicado.

## Endpoints
- `GET  /health` — verificação de saúde
- `POST /api/v1/measurements` — registra uma medição
- `GET  /api/v1/measurements` — lista as mais recentes
- `GET  /api/v1/measurements/nearby?lat=..&lon=..&radius_m=500` — vagas no raio

## Controle de versão (Git)
Primeira vez:
```bash
git init
git add .
git commit -m "Fase 0: base, migrações Alembic e testes"
```
O arquivo `.env` está no `.gitignore` e não deve ser versionado.

## Próximos passos sugeridos
- Fase 1: consolidar o crowdsensing (autenticação, confiabilidade do reporte)
- Fase 2: camada espacial (zonas) e estrutura `zone_occupancy`
- Fase 3: módulo de imagens de satélite (source = satellite)
- Fase 4: integração e fusão das fontes
- Fase 5: modelo preditivo de disponibilidade
