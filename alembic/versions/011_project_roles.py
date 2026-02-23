"""Add project_role to user_projects for per-project permissions.

Revision ID: 011
Revises: 010
Create Date: 2026-02-21

Roles: viewer (AP view only), ap_manage (create/post/reverse invoices, payments, POs),
accountant (full project accounting). Admins are unchanged (full access).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_projects",
        sa.Column("project_role", sa.String(32), nullable=False, server_default="viewer"),
    )


def downgrade() -> None:
    op.drop_column("user_projects", "project_role")
