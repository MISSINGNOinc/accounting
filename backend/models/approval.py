"""
Approval workflows: configurable multi-step approvals for POs and vendor payments.
Workflows are defined per project; documents (e.g. PO) move through steps until approved or denied.
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Enum as SQLEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class ApprovalWorkflowType(str, Enum):
    PURCHASE_ORDER = "purchase_order"
    VENDOR_PAYMENT = "vendor_payment"


class ApprovalWorkflow(Base):
    """Workflow definition: type (PO or vendor payment), name, and ordered steps."""
    __tablename__ = "approval_workflows"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    workflow_type: Mapped[ApprovalWorkflowType] = mapped_column(
        SQLEnum(ApprovalWorkflowType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)

    steps: Mapped[List["ApprovalStep"]] = relationship(
        "ApprovalStep",
        back_populates="workflow",
        order_by="ApprovalStep.step_order",
    )


class ApprovalStep(Base):
    """One step in a workflow: a single approver (user) who must approve."""
    __tablename__ = "approval_steps"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("approval_workflows.id", ondelete="CASCADE"), nullable=False
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    approver_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    workflow: Mapped["ApprovalWorkflow"] = relationship(
        "ApprovalWorkflow", back_populates="steps"
    )


class ApprovalAction(Base):
    """Record of an approver approving or denying a document at a step."""
    __tablename__ = "approval_actions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("approval_workflows.id", ondelete="CASCADE"), nullable=False
    )
    document_type: Mapped[str] = mapped_column(String(32), nullable=False)  # e.g. purchase_order
    document_id: Mapped[int] = mapped_column(Integer, nullable=False)
    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    approver_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(16), nullable=False)  # approved | denied
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
