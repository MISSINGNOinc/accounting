"""Add AP dashboard fields to invoices: effective_date, posted_at, is_urgent.

Revision ID: 007
Revises: 006
Create Date: 2026-02-21

Supports AP lifecycle (effective date, posted date), reversal, and urgent flag.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE ledgersourcetype ADD VALUE IF NOT EXISTS 'invoice_reversal'")
    op.add_column("invoices", sa.Column("effective_date", sa.Date(), nullable=True))
    op.add_column("invoices", sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("invoices", sa.Column("is_urgent", sa.Boolean(), nullable=False, server_default="false"))


def downgrade() -> None:
    op.drop_column("invoices", "is_urgent")
    op.drop_column("invoices", "posted_at")
    op.drop_column("invoices", "effective_date")
    # PostgreSQL does not support removing an enum value; leave invoice_reversal in type
