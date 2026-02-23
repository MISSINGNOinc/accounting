from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import require_admin
from backend.database import get_db
from backend.models.user import User, UserProject, ProjectRole
from backend.models.project import Project
from backend.schemas.admin import (
    ProjectCreate,
    ProjectListItem,
    UserCreate,
    UserListItem,
    UserProjectAssignment,
    UserProjectAssignmentCreate,
)
from backend.auth import hash_password

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserListItem])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    result = await db.execute(select(User).order_by(User.email))
    return [UserListItem.model_validate(u) for u in result.scalars().all()]


@router.post("/users", response_model=UserListItem)
async def create_user(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.email == body.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        full_name=body.full_name,
        role=body.role,
        active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return UserListItem.model_validate(user)


@router.get("/projects", response_model=list[ProjectListItem])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    result = await db.execute(select(Project).order_by(Project.name))
    return [ProjectListItem.model_validate(p) for p in result.scalars().all()]


@router.post("/projects", response_model=ProjectListItem)
async def create_project(
    body: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    slug = body.slug or body.name.lower().replace(" ", "-")[:64]
    result = await db.execute(select(Project).where(Project.slug == slug))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Slug already exists")
    project = Project(name=body.name, slug=slug)
    db.add(project)
    await db.flush()
    await db.refresh(project)
    return ProjectListItem.model_validate(project)


@router.get("/user-projects", response_model=list[UserProjectAssignment])
async def list_user_projects(
    user_id: int | None = Query(None),
    project_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """List user-project assignments, optionally filtered by user_id or project_id."""
    q = select(UserProject).order_by(UserProject.user_id, UserProject.project_id)
    if user_id is not None:
        q = q.where(UserProject.user_id == user_id)
    if project_id is not None:
        q = q.where(UserProject.project_id == project_id)
    result = await db.execute(q)
    rows = result.scalars().all()
    return [
        UserProjectAssignment(user_id=r.user_id, project_id=r.project_id, project_role=r.project_role)
        for r in rows
    ]


@router.post("/user-projects", response_model=UserProjectAssignment)
async def create_user_project(
    body: UserProjectAssignmentCreate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Assign a user to a project with a role. Replaces existing assignment if present."""
    result = await db.execute(
        select(UserProject).where(
            UserProject.user_id == body.user_id,
            UserProject.project_id == body.project_id,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.project_role = body.project_role
        await db.flush()
        await db.refresh(existing)
        return UserProjectAssignment(
            user_id=existing.user_id,
            project_id=existing.project_id,
            project_role=existing.project_role,
        )
    up = UserProject(
        user_id=body.user_id,
        project_id=body.project_id,
        project_role=body.project_role,
    )
    db.add(up)
    await db.flush()
    await db.refresh(up)
    return UserProjectAssignment(
        user_id=up.user_id,
        project_id=up.project_id,
        project_role=up.project_role,
    )


@router.delete("/user-projects", status_code=204)
async def delete_user_project(
    user_id: int = Query(...),
    project_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Remove a user's access to a project."""
    result = await db.execute(
        select(UserProject).where(
            UserProject.user_id == user_id,
            UserProject.project_id == project_id,
        )
    )
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    await db.delete(row)
    return None
