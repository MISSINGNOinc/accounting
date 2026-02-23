#!/bin/bash
# Run the accounting API (ensure PostgreSQL is running and migrations are applied first).
# Usage: ./scripts/run-backend.sh
# Or: ACCOUNTING_DATABASE_URL="postgresql+asyncpg://user:pass@host:5432/accounting" ./scripts/run-backend.sh
set -e
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD"
if [ -d ".venv" ]; then
  . .venv/bin/activate
fi
# If frontend/dist is missing or older than source, remind to rebuild (uses project's .node/bin)
if [ ! -f frontend/dist/index.html ]; then
  echo "Note: frontend/dist not built. To get the full UI (e.g. project dropdown), run: ./scripts/build-frontend.sh"
elif [ -d frontend/src ] && [ frontend/dist/index.html -ot frontend/src/components/Layout.tsx ]; then
  echo "Note: frontend/dist looks older than source. To see latest UI, run: ./scripts/build-frontend.sh"
fi
echo "Starting Film Production Accounting API at /accounting ..."
# Omit --root-path so request paths are not stripped; /accounting/assets/ then matches correctly
exec uvicorn main:app --host 0.0.0.0 --port 8000
