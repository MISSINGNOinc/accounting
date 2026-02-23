"""Purchase orders; can create ledger entries when received/approved."""
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class PurchaseOrderLine(Base):
    """Distribution line for a purchase order: one account and amount per line.
    amount_relieved tracks how much has been invoiced/posted against this line.
    """
    __tablename__ = "purchase_order_lines"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    purchase_order_id: Mapped[int] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        ForeignKey("chart_of_accounts.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    amount_relieved: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"), nullable=False)
    line_description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    tax_incentive_code: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    box_1099: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="RESTRICT"), nullable=False
    )
    ledger_transaction_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ledger_transactions.id", ondelete="SET NULL"), nullable=True
    )
    po_number: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    order_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    tax_incentive_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    flag_1099: Mapped[bool] = mapped_column(default=False, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    approval_status: Mapped[str] = mapped_column(
        String(32), default="draft", nullable=False
    )  # draft | pending_approval | approved | denied
    current_approval_step: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    approval_workflow_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("approval_workflows.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    lines: Mapped[List["PurchaseOrderLine"]] = relationship(
        "PurchaseOrderLine", back_populates="purchase_order", order_by="PurchaseOrderLine.sort_order, PurchaseOrderLine.id"
    )


PurchaseOrderLine.purchase_order = relationship("PurchaseOrder", back_populates="lines")
