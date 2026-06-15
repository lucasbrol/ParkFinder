"""Ambiente de execução das migrações do Alembic."""
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Importa configuração e modelos da aplicação.
from app.core.config import settings
from app.db.base import Base
import app.models.measurement  # noqa: F401  (registra o modelo no metadata)

config = context.config

# Usa a mesma URL de banco da aplicação (do .env), sem duplicar em alembic.ini.
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Tabelas gerenciadas pelo próprio PostGIS — o Alembic deve ignorá-las
# para que um futuro --autogenerate não tente removê-las.
POSTGIS_TABLES = {"spatial_ref_sys"}


def include_object(obj, name, type_, reflected, compare_to):
    if type_ == "table" and name in POSTGIS_TABLES:
        return False
    return True


def run_migrations_offline() -> None:
    """Gera o SQL sem conectar ao banco (alembic ... --sql)."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        include_object=include_object,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Executa as migrações conectando ao banco."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
