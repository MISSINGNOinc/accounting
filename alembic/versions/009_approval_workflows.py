"""Add approval workflows: workflows, steps, actions; PO approval_status and workflow_id.

Revision ID: 009
Revises: 008
Create Date: 2026-02-21

Enables configurable PO (and later vendor payment) approval workflows.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "009"
down_revision: Union[str, None] = "008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "approval_workflows",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("workflow_type", sa.Enum("purchase_order", "vendor_payment", name="approvalworkflowtype"), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_approval_workflows_project_id", "approval_workflows", ["project_id"], unique=False)

    op.create_table(
        "approval_steps",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workflow_id", sa.Integer(), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("approver_user_id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["workflow_id"], ["approval_workflows.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["approver_user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_approval_steps_workflow_id", "approval_steps", ["workflow_id"], unique=False)

    op.create_table(
        "approval_actions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workflow_id", sa.Integer(), nullable=False),
        sa.Column("document_type", sa.String(32), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("step_index", sa.Integer(), nullable=False),
        sa.Column("approver_user_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["workflow_id"], ["approval_workflows.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["approver_user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_approval_actions_document", "approval_actions", ["document_type", "document_id"], unique=False)

    op.add_column("purchase_orders", sa.Column("approval_status", sa.String(32), nullable=False, server_default="draft"))
    op.add_column("purchase_orders", sa.Column("current_approval_step", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("purchase_orders", sa.Column("approval_workflow_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_purchase_orders_approval_workflow",
        "purchase_orders",
        "approval_workflows",
        ["approval_workflow_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_purchase_orders_approval_workflow", "purchase_orders", type_="foreignkey")
    op.drop_column("purchase_orders", "approval_workflow_id")
    op.drop_column("purchase_orders", "current_approval_step")
    op.drop_column("purchase_orders", "approval_status")
    op.drop_index("ix_approval_actions_document", table_name="approval_actions")
    op.drop_table("approval_actions")
    op.drop_index("ix_approval_steps_workflow_id", table_name="approval_steps")
    op.drop_table("approval_steps")
    op.drop_index("ix_approval_workflows_project_id", table_name="approval_workflows")
    op.drop_table("approval_workflows")
    op.execute("DROP TYPE IF EXISTS approvalworkflowtype")
