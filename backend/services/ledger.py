"""
Ledger service: transaction number assignment and GAAP double-entry validation.
All transactions that touch the ledger get a unique transaction number.
"""
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.base import LedgerEntry, LedgerTransaction, LedgerSourceType


async def get_next_transaction_number(session: AsyncSession, project_id: int) -> int:
    """Returns next transaction number for this project (unique per project)."""
    result = await session.execute(
        text(
            "SELECT COALESCE(MAX(transaction_number), 0) + 1 FROM ledger_transactions WHERE project_id = :pid"
        ),
        {"pid": project_id},
    )
    return result.scalar_one()


def validate_balanced_entries(entries: list[dict]) -> None:
    """
    GAAP: total debits must equal total credits for the transaction.
    Raises ValueError if not balanced.
    """
    total_debit = sum(Decimal(str(e.get("debit", 0) or 0)) for e in entries)
    total_credit = sum(Decimal(str(e.get("credit", 0) or 0)) for e in entries)
    if total_debit != total_credit:
        raise ValueError(
            f"Entries must balance: debits={total_debit} credits={total_credit}"
        )


async def create_ledger_transaction(
    session: AsyncSession,
    project_id: int,
    period_id: int,
    source_type: LedgerSourceType,
    source_id: int | None,
    description: str,
    transaction_date,
    entries: list[dict] | None = None,
) -> LedgerTransaction:
    """
    Create a ledger transaction with entries. Assigns transaction number and
    enforces balanced debits/credits. Tax incentive and 1099 box are per entry.
    """
    validate_balanced_entries(entries or [])
    txn_num = await get_next_transaction_number(session, project_id)
    txn = LedgerTransaction(
        transaction_number=txn_num,
        project_id=project_id,
        period_id=period_id,
        source_type=source_type,
        source_id=source_id,
        description=description,
        transaction_date=transaction_date,
    )
    session.add(txn)
    await session.flush()
    for e in entries or []:
        entry = LedgerEntry(
            transaction_id=txn.id,
            account_id=e["account_id"],
            debit=Decimal(str(e.get("debit", 0) or 0)),
            credit=Decimal(str(e.get("credit", 0) or 0)),
            line_description=e.get("line_description"),
            tax_incentive_code=e.get("tax_incentive_code"),
            box_1099=e.get("box_1099"),
        )
        session.add(entry)
    return txn
