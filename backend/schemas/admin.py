from pydantic import BaseModel, EmailStr

from backend.models.user import UserRole, ProjectRole


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None
    role: UserRole = UserRole.MEMBER


class UserListItem(BaseModel):
    id: int
    email: str
    full_name: str | None
    role: UserRole
    active: bool

    class Config:
        from_attributes = True


class ProjectCreate(BaseModel):
    name: str
    slug: str | None = None


class ProjectListItem(BaseModel):
    id: int
    name: str
    slug: str | None

    class Config:
        from_attributes = True


class UserProjectAssignment(BaseModel):
    user_id: int
    project_id: int
    project_role: ProjectRole


class UserProjectAssignmentCreate(BaseModel):
    user_id: int
    project_id: int
    project_role: ProjectRole = ProjectRole.VIEWER
