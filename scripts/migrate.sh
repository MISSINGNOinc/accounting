#!/bin/bash
# Run Alembic migrations. Requires PostgreSQL running and ACCOUNTING_DATABASE_URL set if not default.
# Default: postgresql+asyncpg://postgres:postgres@localhost:5432/accounting
# Create DB first: createdb accounting   (or: psql -c "CREATE DATABASE accounting;")
set -e
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD"
if [ -d ".venv" ]; then
  . .venv/bin/activate
fi
alembic upgrade head
echo "Migrations complete."
