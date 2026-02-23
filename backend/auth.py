"""JWT auth, password hashing, and dependencies for current user and admin."""
from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.database import get_db
from backend.models.user import User, UserRole, UserProject, ProjectRole


security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_access_token(sub: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    to_encode = {"sub": sub, "exp": expire}
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


async def get_current_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> User:
    if not credentials or credentials.scheme != "Bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        sub = payload.get("sub")
        if not sub:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    result = await db.execute(select(User).where(User.email == sub, User.active == True))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user


async def require_admin(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if current_user.role != UserRole.ADMINISTRATOR:
        raise HTTPException(status_code=403, detail="Administrator required")
    return current_user


def get_project_id(
    x_project_id: str | None = Header(None, alias="X-Project-Id"),
) -> int:
    """Dependency: read X-Project-Id header; default 1. Does not check access."""
    if x_project_id is not None:
        try:
            return int(x_project_id)
        except ValueError:
            pass
    return 1


async def _get_allowed_project_ids(db: AsyncSession, user: User) -> frozenset[int] | None:
    """Return set of project IDs the user can access, or None if no restriction (all allowed)."""
    result = await db.execute(
        select(UserProject.project_id).where(UserProject.user_id == user.id)
    )
    ids = frozenset(r[0] for r in result.all())
    if not ids:
        return None  # no rows = backward compat: allow all
    return ids


async def get_project_id_checked(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    x_project_id: str | None = Header(None, alias="X-Project-Id"),
) -> int:
    """Dependency: resolve X-Project-Id and ensure the user can access that project."""
    raw = 1
    if x_project_id is not None:
        try:
            raw = int(x_project_id)
        except ValueError:
            pass
    if current_user.role == UserRole.ADMINISTRATOR:
        return raw
    allowed = await _get_allowed_project_ids(db, current_user)
    if allowed is None:
        return raw
    if raw not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this project",
        )
    return raw


async def _get_project_role(
    db: AsyncSession, user: User, project_id: int
) -> ProjectRole:
    """Return the user's role for this project. Admins are not passed here (caller bypasses)."""
    result = await db.execute(
        select(UserProject.project_role).where(
            UserProject.user_id == user.id,
            UserProject.project_id == project_id,
        )
    )
    row = result.one_or_none()
    if row is not None:
        return row[0]
    # No row: user has access to all projects (backward compat) -> default viewer
    return ProjectRole.VIEWER


def _role_can_ap_manage(role: ProjectRole) -> bool:
    return role in (ProjectRole.AP_MANAGE, ProjectRole.ACCOUNTANT)


def _role_can_accountant(role: ProjectRole) -> bool:
    return role == ProjectRole.ACCOUNTANT


async def require_ap_manage(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int = Depends(get_project_id_checked),
) -> int:
    """Dependency: require AP manage permission (invoices, payments, POs, approvals). Returns project_id."""
    if current_user.role == UserRole.ADMINISTRATOR:
        return project_id
    role = await _get_project_role(db, current_user, project_id)
    if not _role_can_ap_manage(role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="AP create/manage permission required",
        )
    return project_id


async def require_accountant(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int = Depends(get_project_id_checked),
) -> int:
    """Dependency: require accountant permission (journal, ledger, COA, periods). Returns project_id."""
    if current_user.role == UserRole.ADMINISTRATOR:
        return project_id
    role = await _get_project_role(db, current_user, project_id)
    if not _role_can_accountant(role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accountant permission required",
        )
    return project_id
