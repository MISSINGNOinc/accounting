"""Project/instance registry. Each project maps to one database (or schema)."""
from backend.config import settings


def get_registry() -> list[dict]:
    """Return list of project dicts: { id, name, database_url }."""
    return settings.get_projects()


def list_projects_for_api() -> list[dict]:
    """Return list of { id, name } for the GET /projects API (no DB URLs)."""
    return [{"id": p["id"], "name": p["name"]} for p in get_registry()]


def get_database_url(project_id: str) -> str | None:
    """Return database_url for the given project id, or None if not found."""
    reg = get_registry()
    for p in reg:
        if str(p["id"]) == str(project_id):
            return p["database_url"]
    # Single-DB mode: registry has one entry (id "default"); use same DB for any project_id (e.g. 1 from projects table)
    if len(reg) == 1:
        return reg[0]["database_url"]
    return None


def get_default_project_id() -> str | None:
    """Return the first project id (used when X-Project-Id is missing)."""
    reg = get_registry()
    return reg[0]["id"] if reg else None
