"""
Core ledger and period models. GAAP: every financial event is a LedgerTransaction
with numbered, double-entry LedgerEntry rows; periods support soft-lock and close.
"""
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Date,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Numeric,
    String,
    Text,
    Boolean,
    Integer,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class AccountType(str, Enum):
    """GAAP account types (balance sheet and income statement)."""
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class AccountingPeriod(Base):
    """
    Fiscal period. Soft-lock prevents new edits; close permanently locks.
    """
    __tablename__ = "accounting_periods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_soft_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    transactions: Mapped[list["LedgerTransaction"]] = relationship(
        "LedgerTransaction", back_populates="period", order_by="LedgerTransaction.transaction_number"
    )


class ChartOfAccounts(Base):
    """Chart of accounts; each account has a type for GAAP reporting."""
    __tablename__ = "chart_of_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_type: Mapped[AccountType] = mapped_column(
        SQLEnum(AccountType, values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    ledger_entries: Mapped[list["LedgerEntry"]] = relationship(
        "LedgerEntry", back_populates="account"
    )


# Source of the ledger transaction (which module created it)
class LedgerSourceType(str, Enum):
    INVOICE = "invoice"
    INVOICE_REVERSAL = "invoice_reversal"
    PETTY_CASH = "petty_cash"
    PCARD = "pcard"
    PURCHASE_ORDER = "purchase_order"
    JOURNAL = "journal"
    BANK_RECONCILIATION = "bank_reconciliation"
    ADJUSTMENT = "adjustment"


class LedgerTransaction(Base):
    """
    Single ledger transaction (one per business event). GAAP: sum of debits = sum of credits per transaction.
    Tax incentive and 1099 box are on each LedgerEntry (line), not the header.
    """
    __tablename__ = "ledger_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_number: Mapped[int] = mapped_column(Integer, nullable=False)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    period_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("accounting_periods.id", ondelete="RESTRICT"), nullable=False
    )
    source_type: Mapped[LedgerSourceType] = mapped_column(
        SQLEnum(LedgerSourceType, values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
    )
    source_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(String(512), nullable=False)
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    period: Mapped["AccountingPeriod"] = relationship(
        "AccountingPeriod", back_populates="transactions"
    )
    entries: Mapped[list["LedgerEntry"]] = relationship(
        "LedgerEntry", back_populates="transaction", cascade="all, delete-orphan"
    )


class LedgerEntry(Base):
    """Single debit or credit line; double-entry: each transaction has balanced debits/credits.
    Tax incentive code (e.g. 2 chars) and 1099 box number (two digits) are per line."""
    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ledger_transactions.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("chart_of_accounts.id", ondelete="RESTRICT"), nullable=False
    )
    debit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"), nullable=False)
    credit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"), nullable=False)
    line_description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    tax_incentive_code: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    box_1099: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1099 box number (e.g. 1, 2, 7)

    transaction: Mapped["LedgerTransaction"] = relationship(
        "LedgerTransaction", back_populates="entries"
    )
    account: Mapped["ChartOfAccounts"] = relationship(
        "ChartOfAccounts", back_populates="ledger_entries"
    )
