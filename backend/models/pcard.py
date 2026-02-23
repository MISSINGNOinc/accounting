"""Purchasing card transactions; post to ledger when reconciled."""
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class PCardLine(Base):
    """Distribution line for a P-card transaction: one account and amount per line."""
    __tablename__ = "pcard_lines"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pcard_transaction_id: Mapped[int] = mapped_column(
        ForeignKey("pcard_transactions.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        ForeignKey("chart_of_accounts.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    line_description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    tax_incentive_code: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    box_1099: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class PCardTransaction(Base):
    __tablename__ = "pcard_transactions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    vendor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True
    )
    ledger_transaction_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ledger_transactions.id", ondelete="SET NULL"), nullable=True
    )
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    description: Mapped[str] = mapped_column(String(512), nullable=False)
    card_last4: Mapped[Optional[str]] = mapped_column(String(4), nullable=True)
    tax_incentive_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    flag_1099: Mapped[bool] = mapped_column(default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    lines: Mapped[List["PCardLine"]] = relationship(
        "PCardLine", back_populates="pcard_transaction", order_by="PCardLine.sort_order, PCardLine.id"
    )


PCardLine.pcard_transaction = relationship("PCardTransaction", back_populates="lines")
