"""Move tax_incentive_code and 1099 from transaction header to each ledger entry line.

Revision ID: 005
Revises: 004
Create Date: 2026-02-21

- Add tax_incentive_code (str, 8 chars) and box_1099 (int) to ledger_entries.
- Backfill from ledger_transactions (flag_1099 true -> box_1099=1).
- Drop tax_incentive_code and flag_1099 from ledger_transactions.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("ledger_entries", sa.Column("tax_incentive_code", sa.String(8), nullable=True))
    op.add_column("ledger_entries", sa.Column("box_1099", sa.Integer(), nullable=True))

    # Backfill: copy from transaction to each of its entries
    op.execute("""
        UPDATE ledger_entries e
        SET tax_incentive_code = t.tax_incentive_code,
            box_1099 = CASE WHEN t.flag_1099 THEN 1 ELSE NULL END
        FROM ledger_transactions t
        WHERE t.id = e.transaction_id
    """)

    op.drop_column("ledger_transactions", "tax_incentive_code")
    op.drop_column("ledger_transactions", "flag_1099")


def downgrade() -> None:
    op.add_column("ledger_transactions", sa.Column("tax_incentive_code", sa.String(64), nullable=True))
    op.add_column("ledger_transactions", sa.Column("flag_1099", sa.Boolean(), nullable=False, server_default="false"))

    # Copy back from first entry of each transaction (best effort)
    op.execute("""
        UPDATE ledger_transactions t
        SET tax_incentive_code = e.tax_incentive_code,
            flag_1099 = (e.box_1099 IS NOT NULL AND e.box_1099 <> 0)
        FROM (
            SELECT DISTINCT ON (transaction_id) transaction_id, tax_incentive_code, box_1099
            FROM ledger_entries
        ) e
        WHERE e.transaction_id = t.id
    """)

    op.drop_column("ledger_entries", "box_1099")
    op.drop_column("ledger_entries", "tax_incentive_code")
