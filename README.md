# Film Production Accounting

GAAP-oriented film production accounting application: full ledger, accounts payable, payroll-related master data, and cost reporting. Similar in scope to Greenslate and Wrapbook.

**Deployment path:** `143.198.73.96/accounting`

## Features

- **Period-driven ledger:** Accounting periods with **soft lock** (no new edits) and **close** (permanently locked). All ledger transactions get a unique **transaction number**.
- **Chart of accounts** with GAAP account types (asset, liability, equity, revenue, expense).
- **Vendors** with W-9 fields (name, address, EIN, signed date) and 1099 flagging.
- **Bank accounts** and **bank reconciliation** (statement balance, cleared items).
- **Employees** master data for payroll and cost reporting.
- **Transaction modules** (each posts to the ledger with tax incentive coding and 1099 flag):
  - **Invoices** (vendor, amount, post to expense + AP)
  - **Petty cash**
  - **Purchasing cards (P-cards)**
  - **Purchase orders**
  - **Journal entries** (manual double-entry)
- **Cost reporting** by account and by tax incentive code for a period.
- **Double-entry:** Every transaction enforces debits = credits (GAAP).

## Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy (async), PostgreSQL (asyncpg).
- **Frontend:** React 18, TypeScript, Vite. Built to be served at `/accounting/`.
- **Database:** PostgreSQL; migrations via Alembic.

## Setup

### Backend

```bash
cd accounting
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

**Database URL:** The app defaults to `postgresql+asyncpg://postgres:postgres@localhost:5432/accounting`. If you get *password authentication failed for user postgres*:

**Option A – Set the `postgres` user password (so the default URL works):**

```bash
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'postgres';"
```

Then ensure PostgreSQL is configured to allow password auth for local connections. If you use peer auth only, switch to Option B.

**Option B – Use a dedicated user and `.env`:**

```bash
sudo -u postgres psql -c "CREATE USER accounting_app WITH PASSWORD 'your_secure_password';"
sudo -u postgres psql -c "CREATE DATABASE accounting OWNER accounting_app;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE accounting TO accounting_app;"
```

Create `/var/www/html/accounting/.env` (or set in your environment):

```
ACCOUNTING_DATABASE_URL=postgresql+asyncpg://accounting_app:your_secure_password@localhost:5432/accounting
```

Create the DB (if not already) and run migrations:

```bash
# If using Option A: sudo -u postgres createdb accounting
alembic upgrade head
```

Run the API (app is served at `/accounting`; do not use `--root-path` or request paths will be stripped and the API will 404):

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Frontend

**This project does not use system Node/npm.** It ships with Node in `accounting/.node/`. The only server is FastAPI (uvicorn); it serves the built frontend from disk.

To build the frontend and restart everything:

```bash
cd /var/www/html/accounting
./scripts/build-frontend.sh    # uses .node/bin/node and .node/bin/npm, writes to frontend/dist/
./scripts/run-backend.sh      # or: .venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Do **not** tell users to install Node or run `npm run build` manually. Agents should run `./scripts/build-frontend.sh` and restart the backend themselves when frontend or backend changes require it.

For local dev with proxy to the backend (optional, requires the same .node):

```bash
cd frontend && ../.node/bin/npm run dev
```

Vite dev server uses `base: "/accounting/"` and proxies `/accounting/api` and `/accounting/health` to the backend.

### Production (subpath at 143.198.73.96/accounting)

The **only** server is FastAPI (uvicorn). It serves both the API and the built frontend (no nginx, no separate Node server). Build the frontend with `./scripts/build-frontend.sh`, then run `./scripts/run-backend.sh` (or `uvicorn main:app --host 0.0.0.0 --port 8000`). Open **http://143.198.73.96:8000/accounting/** (or port 80 if you have permission). The built frontend is served from `frontend/dist/` (or `accounting-frontend-build/` if present).

## API overview

All routes are under `/accounting/api` when the app is mounted at `/accounting`:

- `GET/POST /periods` – list, create
- `POST /periods/{id}/soft-lock`, `.../close`, `.../unlock`
- `GET/POST/PATCH/DELETE /chart-of-accounts`
- `GET/POST/PATCH/DELETE /vendors`
- `GET/POST/PATCH/DELETE /banks`
- `GET/POST/PATCH/DELETE /employees`
- `GET /ledger/transactions` (optional `?period_id=`)
- `GET/POST /invoices`, `POST /invoices/{id}/post` (body: period_id, expense_account_id, ap_account_id)
- `GET/POST /petty-cash`, `POST /petty-cash/{id}/post`
- `GET/POST /pcards`, `POST /pcards/{id}/post`
- `GET/POST /purchase-orders`, `POST /purchase-orders/{id}/post`
- `GET/POST /journal` (body includes period_id, transaction_date, description, entries[])
- `GET/POST /reconciliations`, `POST /reconciliations/{id}/complete`
- `GET /cost-report/by-account?period_id=`, `GET /cost-report/by-tax-incentive?period_id=`

## First run

1. Create an accounting period (e.g. "2025-01", start/end dates).
2. Add chart of accounts (e.g. expense, AP, cash accounts).
3. Add vendors, then create and post invoices (or journal entries) into an open period.
4. Use **Periods** to soft-lock when done with edits, then close the period to lock permanently.
