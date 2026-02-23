"""List projects (for dropdown); any authenticated user. Returns only projects the user can access."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import _get_allowed_project_ids, _get_project_role, get_current_user
from backend.database import get_db
from backend.models.project import Project
from backend.models.user import User, UserRole, UserProject

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectOption(BaseModel):
    id: int
    name: str
    slug: str | None
    project_role: str | None = None  # viewer, ap_manage, accountant; null = admin (full access)

    class Config:
        from_attributes = True


@router.get("", response_model=list[ProjectOption])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(Project).order_by(Project.name)
    if current_user.role != UserRole.ADMINISTRATOR:
        allowed = await _get_allowed_project_ids(db, current_user)
        if allowed is not None:
            q = q.where(Project.id.in_(allowed))
    result = await db.execute(q)
    projects = result.scalars().all()
    if current_user.role == UserRole.ADMINISTRATOR:
        return [
            ProjectOption(id=p.id, name=p.name, slug=p.slug, project_role=None)
            for p in projects
        ]
    out = []
    for p in projects:
        role = await _get_project_role(db, current_user, p.id)
        out.append(ProjectOption(id=p.id, name=p.name, slug=p.slug, project_role=role.value))
    return out
