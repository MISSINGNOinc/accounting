"""Add budget_lines for budget vs actual / EFC reporting.

Revision ID: 012
Revises: 011
Create Date: 2026-02-21

One row per (project_id, account_id) with budget amount.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "012"
down_revision: Union[str, None] = "011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "budget_lines",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["chart_of_accounts.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("project_id", "account_id", name="uq_budget_lines_project_account"),
    )
    op.create_index("ix_budget_lines_project_id", "budget_lines", ["project_id"], unique=False)
    op.create_index("ix_budget_lines_account_id", "budget_lines", ["account_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_budget_lines_account_id", table_name="budget_lines")
    op.drop_index("ix_budget_lines_project_id", table_name="budget_lines")
    op.drop_table("budget_lines")
