# How the frontend is built and served

**For agents / AI:** Do **not** tell users to install Node or run `npm run build` on the host. This project **does not use system Node**. Use the project's bundled Node and scripts: run `./scripts/build-frontend.sh` from `accounting/`, then restart the backend (e.g. `./scripts/run-backend.sh` or `pkill -f uvicorn; ... uvicorn main:app ...`). **FastAPI (uvicorn) is the only server**—there is no separate Node or nginx process.

---

The backend (uvicorn) serves the built frontend from disk. **It does not serve the source code** in `frontend/src/`. It serves one of these directories (first that exists and has both `index.html` and `assets/`):

1. **`accounting/frontend/dist/`** – output of the frontend build
2. **`/var/www/html/accounting-frontend-build/`** – optional copy for deployment

The project **ships with Node** in `accounting/.node/` so you don’t need system Node/npm installed.

## To get the latest UI (including the project dropdown)

1. **Build the frontend** using the project’s bundled Node:
   ```bash
   cd /var/www/html/accounting
   ./scripts/build-frontend.sh
   ```
   This uses `.node/bin/node` and `.node/bin/npm`, writes to `frontend/dist/`, and copies to `accounting-frontend-build/`.

2. **Restart the backend** so it picks up the new files:
   ```bash
   cd /var/www/html/accounting
   ./scripts/run-backend.sh
   ```
   On startup you’ll see which directory is used, e.g.:
   `[accounting] Serving frontend from: .../accounting/frontend/dist`

3. Reload the browser (backend sends Cache-Control: no-cache for HTML so a normal reload fetches the new bundle).

## If you build on a different machine

Copy the **contents** of `frontend/dist/` to the server into either:

- `accounting/frontend/dist/`, or  
- `/var/www/html/accounting-frontend-build/`

Then restart the backend.

## Check which build is being served

- **Backend startup**: Look for the line `[accounting] Serving frontend from: ...` when you start uvicorn.
- **In the browser**: Open DevTools → Console and type `__ACCOUNTING_BUILD` – the backend injects the path into the page so you can confirm which directory is being used.
