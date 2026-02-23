"""Add distribution line tables: invoice_lines, petty_cash_lines, purchase_order_lines, pcard_lines.

Revision ID: 006
Revises: 005
Create Date: 2026-02-21

Each line has: parent_id (FK), account_id (FK chart_of_accounts), amount, optional line_description,
tax_incentive_code, box_1099, sort_order. Posting uses these lines to create one ledger debit per line.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "invoice_lines",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("invoice_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("line_description", sa.String(512), nullable=True),
        sa.Column("tax_incentive_code", sa.String(8), nullable=True),
        sa.Column("box_1099", sa.Integer(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["chart_of_accounts.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_invoice_lines_invoice_id", "invoice_lines", ["invoice_id"], unique=False)

    op.create_table(
        "petty_cash_lines",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("petty_cash_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("line_description", sa.String(512), nullable=True),
        sa.Column("tax_incentive_code", sa.String(8), nullable=True),
        sa.Column("box_1099", sa.Integer(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["petty_cash_id"], ["petty_cash.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["chart_of_accounts.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_petty_cash_lines_petty_cash_id", "petty_cash_lines", ["petty_cash_id"], unique=False)

    op.create_table(
        "purchase_order_lines",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("purchase_order_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("line_description", sa.String(512), nullable=True),
        sa.Column("tax_incentive_code", sa.String(8), nullable=True),
        sa.Column("box_1099", sa.Integer(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["purchase_order_id"], ["purchase_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["chart_of_accounts.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_purchase_order_lines_po_id", "purchase_order_lines", ["purchase_order_id"], unique=False)

    op.create_table(
        "pcard_lines",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("pcard_transaction_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("line_description", sa.String(512), nullable=True),
        sa.Column("tax_incentive_code", sa.String(8), nullable=True),
        sa.Column("box_1099", sa.Integer(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["pcard_transaction_id"], ["pcard_transactions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["chart_of_accounts.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_pcard_lines_pcard_transaction_id", "pcard_lines", ["pcard_transaction_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_pcard_lines_pcard_transaction_id", table_name="pcard_lines")
    op.drop_table("pcard_lines")
    op.drop_index("ix_purchase_order_lines_po_id", table_name="purchase_order_lines")
    op.drop_table("purchase_order_lines")
    op.drop_index("ix_petty_cash_lines_petty_cash_id", table_name="petty_cash_lines")
    op.drop_table("petty_cash_lines")
    op.drop_index("ix_invoice_lines_invoice_id", table_name="invoice_lines")
    op.drop_table("invoice_lines")
