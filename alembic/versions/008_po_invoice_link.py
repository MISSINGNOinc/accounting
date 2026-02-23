"""Link invoices to purchase orders and track relieved amounts on PO lines.

Revision ID: 008
Revises: 007
Create Date: 2026-02-21

Enables PO–invoice linkage: invoice can reference a PO; invoice lines can reference
PO lines; PO lines track amount_relieved for commitment vs actual.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "invoices",
        sa.Column("purchase_order_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_invoices_purchase_order",
        "invoices",
        "purchase_orders",
        ["purchase_order_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_invoices_purchase_order_id", "invoices", ["purchase_order_id"], unique=False)

    op.add_column(
        "invoice_lines",
        sa.Column("purchase_order_line_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_invoice_lines_po_line",
        "invoice_lines",
        "purchase_order_lines",
        ["purchase_order_line_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.add_column(
        "purchase_order_lines",
        sa.Column("amount_relieved", sa.Numeric(18, 2), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("purchase_order_lines", "amount_relieved")
    op.drop_constraint("fk_invoice_lines_po_line", "invoice_lines", type_="foreignkey")
    op.drop_column("invoice_lines", "purchase_order_line_id")
    op.drop_index("ix_invoices_purchase_order_id", table_name="invoices")
    op.drop_constraint("fk_invoices_purchase_order", "invoices", type_="foreignkey")
    op.drop_column("invoices", "purchase_order_id")
