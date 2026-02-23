"""Alembic env for async migrations. Uses sync connection for DDL."""
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from backend.database import Base
from backend.config import settings

# Import all models so Base.metadata is complete
from backend.models import (  # noqa: F401
    AccountingPeriod,
    ChartOfAccounts,
    LedgerEntry,
    LedgerTransaction,
    Vendor,
    BankAccount,
    Employee,
    Invoice,
    PettyCash,
    PCardTransaction,
    PurchaseOrder,
    JournalEntry,
    BankReconciliation,
    BankReconciliationLine,
)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Use sync URL for Alembic (replace asyncpg with psycopg2 for migrations if needed)
target_metadata = Base.metadata
sync_url = settings.database_url.replace("+asyncpg", "").replace("postgresql+asyncpg", "postgresql")
config.set_main_option("sqlalchemy.url", sync_url)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode with sync engine."""
    connectable = context.config.attributes.get("connection", None)
    if connectable is None:
        from sqlalchemy import create_engine
        connectable = create_engine(
            config.get_main_option("sqlalchemy.url"),
            poolclass=pool.NullPool,
        )
    with connectable.connect() as connection:
        do_run_migrations(connection)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
