"""Add user_projects for per-user project access.

Revision ID: 004
Revises: 003
Create Date: 2026-02-21

When a user has rows in user_projects, they can only access those projects.
Admins can access all. Users with no rows can access all (backward compat).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_projects",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "project_id"),
    )
    op.create_index("ix_user_projects_user_id", "user_projects", ["user_id"])
    op.create_index("ix_user_projects_project_id", "user_projects", ["project_id"])


def downgrade() -> None:
    op.drop_index("ix_user_projects_project_id", table_name="user_projects")
    op.drop_index("ix_user_projects_user_id", table_name="user_projects")
    op.drop_table("user_projects")
