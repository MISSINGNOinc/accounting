from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.reconciliation import BankReconciliation

router = APIRouter(prefix="/reconciliations", tags=["reconciliations"])


class ReconciliationCreateBody:
    bank_account_id: int
    period_id: int
    statement_date: str  # date
    statement_balance: float


@router.get("")
async def reconciliation_list(
    bank_account_id: int | None = None,
    period_id: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    q = select(BankReconciliation).order_by(BankReconciliation.statement_date.desc())
    if bank_account_id is not None:
        q = q.where(BankReconciliation.bank_account_id == bank_account_id)
    if period_id is not None:
        q = q.where(BankReconciliation.period_id == period_id)
    result = await db.execute(q)
    rows = result.scalars().all()
    return [
        {
            "id": r.id,
            "bank_account_id": r.bank_account_id,
            "period_id": r.period_id,
            "statement_date": r.statement_date.isoformat(),
            "statement_balance": str(r.statement_balance),
            "reconciled_at": r.reconciled_at.isoformat() if r.reconciled_at else None,
            "status": r.status,
        }
        for r in rows
    ]


@router.post("")
async def reconciliation_create(
    body: dict,
    db: AsyncSession = Depends(get_db),
):
    """Create a bank reconciliation (draft). statement_date as YYYY-MM-DD."""
    from datetime import date
    rec = BankReconciliation(
        bank_account_id=body["bank_account_id"],
        period_id=body["period_id"],
        statement_date=date.fromisoformat(body["statement_date"]),
        statement_balance=body["statement_balance"],
        status="draft",
    )
    db.add(rec)
    await db.flush()
    await db.refresh(rec)
    return {
        "id": rec.id,
        "bank_account_id": rec.bank_account_id,
        "period_id": rec.period_id,
        "statement_date": rec.statement_date.isoformat(),
        "statement_balance": str(rec.statement_balance),
        "status": rec.status,
    }


@router.post("/{recon_id}/complete")
async def reconciliation_complete(
    recon_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(BankReconciliation).where(BankReconciliation.id == recon_id)
    )
    rec = result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Reconciliation not found")
    rec.status = "completed"
    rec.reconciled_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(rec)
    return {"status": "completed", "reconciled_at": rec.reconciled_at.isoformat()}
