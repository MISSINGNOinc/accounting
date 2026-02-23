"""Petty cash disbursements; post to ledger when approved."""
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class PettyCashLine(Base):
    """Distribution line for petty cash: one account and amount per line."""
    __tablename__ = "petty_cash_lines"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    petty_cash_id: Mapped[int] = mapped_column(
        ForeignKey("petty_cash.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        ForeignKey("chart_of_accounts.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    line_description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    tax_incentive_code: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    box_1099: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class PettyCash(Base):
    __tablename__ = "petty_cash"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    ledger_transaction_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ledger_transactions.id", ondelete="SET NULL"), nullable=True
    )
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    description: Mapped[str] = mapped_column(String(512), nullable=False)
    tax_incentive_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    flag_1099: Mapped[bool] = mapped_column(default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    lines: Mapped[List["PettyCashLine"]] = relationship(
        "PettyCashLine", back_populates="petty_cash", order_by="PettyCashLine.sort_order, PettyCashLine.id"
    )


PettyCashLine.petty_cash = relationship("PettyCash", back_populates="lines")
