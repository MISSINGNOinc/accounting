"""
Film Production Accounting - FastAPI application.
Served at subpath /accounting; GAAP-oriented ledger, AP, and payroll modules.
Can run as a single process: serves API at /accounting/api and frontend at /accounting/ (no nginx required).
"""
import pathlib

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response

from backend.config import settings
from backend.routers import (
    admin,
    approvals,
    auth,
    banks,
    budget,
    coa,
    cost_report,
    employees,
    invoices,
    journal,
    ledger,
    payments,
    pcards,
    periods,
    petty_cash,
    projects,
    purchase_orders,
    reconciliation,
    reports,
    vendors,
)

app = FastAPI(
    title=settings.app_name,
    description="Film production accounting: ledger, AP, payroll, cost reporting, bank reconciliation.",
    # No root_path: we serve everything from this process (no nginx); root_path can break route matching for /accounting/assets/
    redirect_slashes=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CollapseAccountingPathMiddleware(BaseHTTPMiddleware):
    """If a proxy repeatedly adds /accounting, collapse e.g. /accounting/accounting/accounting/ -> /accounting/."""

    async def dispatch(self, request: Request, call_next):
        path = request.scope.get("path") or ""
        if path.startswith("/accounting/"):
            # Collapse repeated /accounting segments so we only have one
            while "/accounting/accounting" in path or path == "/accounting/accounting":
                path = path.replace("/accounting/accounting", "/accounting", 1)
            request.scope["path"] = path
        return await call_next(request)


app.add_middleware(CollapseAccountingPathMiddleware)

# API under /accounting/api so one server can serve both API and frontend
api_prefix = "/accounting/api"
app.include_router(auth.router, prefix=api_prefix)
app.include_router(admin.router, prefix=api_prefix)
app.include_router(projects.router, prefix=api_prefix)
app.include_router(periods.router, prefix=api_prefix)
app.include_router(coa.router, prefix=api_prefix)
app.include_router(vendors.router, prefix=api_prefix)
app.include_router(banks.router, prefix=api_prefix)
app.include_router(employees.router, prefix=api_prefix)
app.include_router(ledger.router, prefix=api_prefix)
app.include_router(invoices.router, prefix=api_prefix)
app.include_router(petty_cash.router, prefix=api_prefix)
app.include_router(pcards.router, prefix=api_prefix)
app.include_router(purchase_orders.router, prefix=api_prefix)
app.include_router(journal.router, prefix=api_prefix)
app.include_router(reconciliation.router, prefix=api_prefix)
app.include_router(cost_report.router, prefix=api_prefix)
app.include_router(reports.router, prefix=api_prefix)
app.include_router(approvals.router, prefix=api_prefix)
app.include_router(payments.router, prefix=api_prefix)
app.include_router(budget.router, prefix=api_prefix)

# --- Static files (single uvicorn process, no nginx): resolve paths first, then register asset routes before SPA ---
_app_dir = pathlib.Path(__file__).resolve().parent
# Prefer frontend/dist so "npm run build" in frontend/ is served without copying to accounting-frontend-build
_candidates = [
    _app_dir / "frontend" / "dist",
    _app_dir.parent / "accounting-frontend-build",
]
_static_root = None
for cand in _candidates:
    if (cand / "index.html").exists() and (cand / "assets").is_dir():
        _static_root = cand
        break
if _static_root is None:
    _static_root = _candidates[0] if _candidates[0].exists() else _candidates[1]

_assets_dir = _static_root / "assets"

# Log so you can confirm which build is being served (visible when starting uvicorn)
import sys
_build_path = _static_root.resolve()
print(f"[accounting] Serving frontend from: {_build_path}", file=sys.stderr)
print(f"[accounting] To get the project dropdown: run 'npm run build' in frontend/, then restart. Or copy frontend/dist/ to {_candidates[1]}", file=sys.stderr)
sys.stderr.flush()


def _serve_asset(asset_path: str):
    """Serve a single file from the assets directory."""
    asset_path = asset_path.rstrip("/")  # avoid trailing slash breaking file lookup
    if not asset_path or ".." in asset_path or asset_path.startswith("/"):
        raise HTTPException(status_code=404, detail="Not found")
    for base in [_static_root] + [c for c in _candidates if c != _static_root]:
        assets_dir = base / "assets"
        if not assets_dir.is_dir():
            continue
        file_path = (assets_dir / asset_path).resolve()
        try:
            file_path.relative_to(assets_dir.resolve())
        except ValueError:
            continue
        if file_path.is_file():
            media_type = "application/javascript" if asset_path.endswith(".js") else "text/css" if asset_path.endswith(".css") else None
            return FileResponse(str(file_path), media_type=media_type)
    raise HTTPException(status_code=404, detail=f"Asset not found: {asset_path}")


# Register asset routes first so /accounting/assets/... is matched before the SPA route
if _assets_dir.is_dir():
    @app.get("/accounting/assets/{asset_path:path}")
    def serve_asset_accounting(asset_path: str):
        return _serve_asset(asset_path)

    @app.get("/assets/{asset_path:path}")
    def serve_asset_root(asset_path: str):
        return _serve_asset(asset_path)


@app.get("/accounting/health")
def health():
    return {"status": "ok", "app": settings.app_name}


def _debug_path_response(request: Request):
    assets_dir = _static_root / "assets"
    try:
        asset_files = list(assets_dir.iterdir())[:10] if assets_dir.is_dir() else []
    except Exception:
        asset_files = []
    return {
        "path": request.scope.get("path"),
        "root_path": request.scope.get("root_path"),
        "static_root": str(_static_root),
        "static_root_exists": _static_root.exists(),
        "assets_dir_exists": assets_dir.is_dir(),
        "sample_assets": [p.name for p in asset_files],
    }


@app.get("/accounting/debug-path")
def debug_path_accounting(request: Request):
    return _debug_path_response(request)


@app.get("/debug-path")
def debug_path_root(request: Request):
    return _debug_path_response(request)


def _serve_index():
    """Serve the SPA index so the frontend loads. Injects build path for debugging."""
    index_path = _static_root / "index.html"
    if not index_path.exists():
        raise RuntimeError(f"Frontend not built: missing {index_path}. Run 'npm run build' in frontend/.")
    html = index_path.read_text(encoding="utf-8")
    # Inject so you can see in browser console which directory is being served (e.g. window.__ACCOUNTING_BUILD)
    inject = f'<script>window.__ACCOUNTING_BUILD="{str(_static_root.resolve())}";</script>'
    if "</body>" in html:
        html = html.replace("</body>", f"{inject}\n</body>", 1)
    else:
        html = html + inject
    return Response(
        content=html,
        media_type="text/html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
    )


@app.get("/")
@app.get("/accounting")
@app.get("/accounting/")
def serve_spa():
    return _serve_index()


# SPA catch-all: serve index.html for any other /accounting/* so client-side routes work on reload
@app.get("/accounting/{path:path}")
def serve_spa_catchall(path: str):
    if path.startswith("api/") or path.startswith("assets/"):
        raise HTTPException(status_code=404, detail="Not found")
    return _serve_index()


@app.get("/accounting/favicon.ico")
def accounting_favicon():
    favicon = _static_root / "favicon.ico"
    if favicon.exists():
        return FileResponse(str(favicon))
    return Response(status_code=204)
