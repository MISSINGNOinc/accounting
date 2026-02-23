# Agent brief: Multi-project / multi-database switch

## Task

Adjust the accounting app so the user can **switch between multiple instances/databases (separate projects)** by selecting the project from a **dropdown at the top** of the UI. Each "project" is a separate database (or separate schema/tenant); switching the dropdown should switch all API calls and UI state to that project.

---

## App overview

- **What it is:** Film production accounting app (GAAP ledger, AP, payroll-style modules). One FastAPI backend, one React SPA frontend, one PostgreSQL DB per “instance.”
- **Where it lives:** `/var/www/html/accounting/` (backend + frontend). Served at `143.198.73.96/accounting` (single uvicorn process serves both API and static; no nginx required).
- **Workspace rules:** See `/var/www/html/.cursor/rules/workspace-standards.mdc`: FastAPI + PostgreSQL (async), React + TypeScript, no inline CSS/JS, subpath deployment.

---

## Backend (FastAPI, Python)

- **Entry:** `main.py` — creates app, mounts routers under **`/accounting/api`** (e.g. `/accounting/api/periods`, `/accounting/api/vendors`), serves SPA at `/accounting/`, has middleware that collapses repeated `/accounting` path segments.
- **Config:** `backend/config.py` — `Settings` with `database_url` (single URL), `base_path="/accounting"`. Env prefix `ACCOUNTING_`, optional `.env`.
- **Database:** `backend/database.py` — single `engine` from `settings.database_url`, single `AsyncSessionLocal`, single `get_db()` dependency. **All routers use `db: AsyncSession = Depends(get_db)`**; there is no project/tenant parameter today.
- **Routers:** All under `backend/routers/`: `periods`, `coa`, `vendors`, `banks`, `employees`, `ledger`, `invoices`, `petty_cash`, `pcards`, `purchase_orders`, `journal`, `reconciliation`, `cost_report`. They all call `get_db()` and use the one global engine/session factory.
- **Models:** `backend/models/` — periods, chart_of_accounts, ledger_transactions, ledger_entries, vendors, bank_accounts, employees, invoices, petty_cash, pcard_transactions, purchase_orders, journal_entries, bank_reconciliations. No `project_id` or tenant column; schema is single-tenant.

---

## Frontend (React, TypeScript, Vite)

- **Entry:** `src/main.tsx` — `BrowserRouter` with **`basename="/accounting"`**. Routes in `App.tsx`: `/`, `/periods`, `/chart-of-accounts`, `/vendors`, etc.
- **Layout:** `src/components/Layout.tsx` — sidebar with “Accounting” title and nav links; **no project selector**. All pages render inside this layout.
- **API client:** `src/api/client.ts` — `getBase()` = `origin + '/accounting'`, `apiBase()` = `getBase() + '/api'`. `api()`, `apiGet()`, `apiPost()`, etc. build URLs as **`/accounting/api/<path>`**. There is **no project or header** sent to the backend today.
- **Styles:** `src/styles/` — `global.css`, `Layout.module.css`, `Page.module.css`. No inline styles; use CSS modules or dedicated files.
- **Pages:** `src/pages/` — one per module (Dashboard, PeriodsPage, ChartOfAccountsPage, VendorsPage, etc.). They call `apiGet('/periods')`, `apiPost('/vendors', body)`, etc. with no project context.

---

## Current data flow

1. User opens `http://host:8000/accounting/` → SPA loads, all API calls go to same origin with path `/accounting/api/...`.
2. Backend `get_db()` always returns a session to the **single** DB in `settings.database_url`.
3. No notion of “current project” in frontend or backend.

---

## Implementation direction (for the agent)

- **Backend**
  - Introduce a **project/instance registry**: either a small config (e.g. list of `{ id, name, database_url }`) or a bootstrap DB that only stores projects and their DB URLs. Each “project” = one database (or one schema, if you prefer schema-based tenancy).
  - **Per-request project selection:** Either (a) a header (e.g. `X-Project-Id`) or (b) a query/body param on key endpoints. Recommend **header** so every request can be scoped without changing all route signatures.
  - **Session per project:** Replace or wrap `get_db()` so the session is bound to the project chosen for the request (e.g. engine/session factory per database URL, keyed by project id). Ensure connection pooling is per-database (e.g. one engine per URL).
  - **New endpoint:** e.g. `GET /accounting/api/projects` returning `[{ id, name }]` (and optionally a default) so the frontend can populate the dropdown.
  - Keep existing routers; they continue to use `Depends(get_db)` (or a new dependency that resolves DB from the request’s project). No need to add `project_id` to every table if each project is a separate DB; if you use a single DB with schemas, then add tenant/project where needed.

- **Frontend**
  - **Project selector:** Add a **dropdown at the top** of the app (e.g. in `Layout.tsx` next to or above “Accounting”). Options come from `GET /accounting/api/projects`. Persist selected project (e.g. `localStorage` + URL searchParam) so refresh and direct links keep the same project.
  - **Send project on every request:** Set a header (e.g. `X-Project-Id: <id>`) in the API client for all `api()`, `apiGet()`, `apiPost()`, etc., using the currently selected project. If none selected, either show a “Select project” state or use a default from the API.
  - **Re-fetch or invalidate data when project changes:** When the user changes the dropdown, clear or refetch data that depends on the project (e.g. periods, vendors, ledger). Optionally use a small context (e.g. React context) for “current project” so all pages and the API client read from one place.

- **Migrations / DB per project**
  - If each project is a **separate database**, run the same Alembic migrations (or schema) against each DB when a new project is created. If you use a **bootstrap/registry DB** that only stores project list and URLs, keep that separate from project DBs.
  - Document how to add a new project (e.g. create DB, run migrations, add entry to registry).

---

## Files to touch (summary)

| Area | Files |
|------|--------|
| Backend config / registry | `backend/config.py` (or new `backend/projects.py` / registry module) |
| Backend DB session | `backend/database.py` (engine/session per project; dependency that reads header and returns correct session) |
| Backend projects API | New router or add `GET /accounting/api/projects` in a small router; include in `main.py` |
| Backend routers | All routers: ensure they use the project-scoped `get_db` (or equivalent) dependency |
| Frontend layout | `src/components/Layout.tsx` — add project dropdown at top |
| Frontend API client | `src/api/client.ts` — add `X-Project-Id` (or similar) from current project; optionally accept project param |
| Frontend state/context | Optional: `src/context/ProjectContext.tsx` (or similar) for current project id/name and setter |
| Frontend pages | Ensure they refetch or clear data when project changes (or rely on a single source of truth that does) |
| Styles | `src/styles/Layout.module.css` (or new) for dropdown; no inline CSS |

---

## Out of scope for this task

- Authentication / login (no auth in the app today).
- Migrating existing data from the current single DB into multiple projects (unless the agent chooses to add a “create project from existing DB” flow).
- Changing the base path or deployment URL.

---

## Quick reference paths

- App root: `/var/www/html/accounting/`
- Backend: `backend/` (config, database, models, routers, services, schemas)
- Frontend: `frontend/` (Vite; `src/`: main, App, components, pages, api, styles)
- Run backend: `./scripts/run-backend.sh` (from app root)
- Build frontend: run **`./scripts/build-frontend.sh`** from `accounting/` (uses bundled Node in `.node/bin`; do not use system Node or `npm run build`). Then restart the backend. See `docs/BUILD-AND-SERVE.md`. FastAPI (uvicorn) is the only server.

---

## Adding a new project

1. **Create the database** (e.g. in PostgreSQL): `CREATE DATABASE accounting_project2;`
2. **Run migrations** against the new DB (same schema as existing project):  
   `ACCOUNTING_DATABASE_URL="postgresql+asyncpg://user:pass@host:5432/accounting_project2" alembic upgrade head` (from app root; or use your project’s migration command).
3. **Register the project** via config: set `ACCOUNTING_PROJECTS` to a JSON array of `{ "id", "name", "database_url" }`.  
   Example (single default + one extra):  
   `ACCOUNTING_PROJECTS='[{"id":"default","name":"Default","database_url":"postgresql+asyncpg://..."},{"id":"project2","name":"Project 2","database_url":"postgresql+asyncpg://.../accounting_project2"}]'`  
   If `ACCOUNTING_PROJECTS` is unset or empty, the app uses a single project `"default"` with `ACCOUNTING_DATABASE_URL`.

Use this brief so the agent can implement the project dropdown and backend project/DB switching without re-discovering the whole codebase.
