# Deployment checklist – Film Production Accounting

Use this after PostgreSQL is working and migrations have run.

## Required to be fully live at 143.198.73.96/accounting

### 1. Migrations applied
```bash
cd /var/www/html/accounting
source .venv/bin/activate
export PYTHONPATH="$PWD"
alembic upgrade head
```

### 2. Backend running
The API must be running and reachable (e.g. on port 8000).

**One-off (foreground):**
```bash
cd /var/www/html/accounting
./scripts/run-backend.sh
```

**As a service (recommended):** Use the systemd unit in `docs/accounting-api.service.example` (copy to `/etc/systemd/system/`, edit paths/user, then `sudo systemctl enable --now accounting-api`).

### 3. Frontend at /accounting/
The FastAPI app serves both the API and the built frontend from `frontend/dist/` (or `accounting-frontend-build/` if present). **Do not use system Node.** Build with the project script: `./scripts/build-frontend.sh` (uses `accounting/.node/bin`). Then restart the backend.


### 4. Open the app
After starting the API (e.g. `./scripts/run-backend.sh`), open **http://143.198.73.96:8000/accounting/** in your browser. The same process serves the UI and the API.

---

## Optional next steps

| Item | Notes |
|------|--------|
| **First-time data** | Create a period (e.g. “2025-01”), add Chart of Accounts (e.g. expense, AP, cash), add a vendor, then create/post an invoice. |
| **HTTPS** | Use a reverse proxy with TLS (e.g. Let’s Encrypt) so the app is served over https. |
| **Authentication** | App has no login yet; add auth (e.g. JWT, OAuth) if the app is exposed beyond a trusted network. |
| **Payroll runs** | Employee master data exists; actual payroll calculation/pay stubs would be a separate module. |
| **Backups** | Schedule PostgreSQL backups (`pg_dump`) and store them off-server. |

---

## Quick verification

- Backend: `curl -s http://localhost:8000/accounting/health` → `{"status":"ok",...}`
- API from frontend: Open app, go to Periods or Chart of Accounts; if lists load, the API and backend are working.
