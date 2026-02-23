"""User accounts, roles, and project access."""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class UserRole(str, Enum):
    MEMBER = "member"
    ADMINISTRATOR = "administrator"


class ProjectRole(str, Enum):
    """Per-project role. Only applies when user has rows in user_projects."""
    VIEWER = "viewer"           # AP / POs view only
    AP_MANAGE = "ap_manage"     # Create and manage invoices, payments, POs, approvals
    ACCOUNTANT = "accountant"   # Full project accounting (journal, ledger, COA, periods, etc.)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
        default=UserRole.MEMBER,
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    allowed_projects: Mapped[list["UserProject"]] = relationship(
        "UserProject", back_populates="user", cascade="all, delete-orphan"
    )


class UserProject(Base):
    """Which projects a user can access and their role. If empty, user can access all (backward compat)."""
    __tablename__ = "user_projects"

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    project_role: Mapped[ProjectRole] = mapped_column(
        SQLEnum(ProjectRole, values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
        default=ProjectRole.VIEWER,
    )

    user: Mapped["User"] = relationship("User", back_populates="allowed_projects")
