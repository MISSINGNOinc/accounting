"""Sync projects.id sequence after explicit INSERT with id=1.

Revision ID: 003
Revises: 002
Create Date: 2026-02-21

Without this, the next INSERT into projects gets id=1 again (sequence still at 1).
"""
from typing import Sequence, Union

from alembic import op


revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "SELECT setval(pg_get_serial_sequence('projects', 'id'), "
        "COALESCE((SELECT MAX(id) FROM projects), 1))"
    )


def downgrade() -> None:
    pass
