import logging
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import (
    build_sqlalchemy_connect_args,
    get_settings,
    is_supabase_transaction_pooler,
)
from app.database.database import Base
from app.database import models as _models  # noqa: F401

config = context.config
logger = logging.getLogger("alembic.env")

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _get_migration_url() -> str:
    """Resolve normalized migration URI directly from settings without configparser interpolation."""
    return get_settings().effective_migration_database_url


def run_migrations_offline() -> None:
    url = _get_migration_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=url.lower().startswith("sqlite"),
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = _get_migration_url()
    if is_supabase_transaction_pooler(url):
        logger.warning(
            "Migration URL points to Supabase Transaction Pooler (port 6543). "
            "Prefer setting MIGRATION_DATABASE_URL to the Session Pooler (port 5432) "
            "or Direct connection for DDL migrations."
        )

    connectable = create_engine(
        url,
        connect_args=build_sqlalchemy_connect_args(url),
        poolclass=pool.NullPool,
        future=True,
    )
    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                render_as_batch=connection.dialect.name == "sqlite",
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
