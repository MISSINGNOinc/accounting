from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked
from backend.database import get_db
from backend.models.base import LedgerTransaction
from backend.schemas.ledger import LedgerEntryResponse, LedgerTransactionResponse

router = APIRouter(prefix="/ledger", tags=["ledger"])


@router.get("/transactions", response_model=list[LedgerTransactionResponse])
async def ledger_transactions_list(
    period_id: int | None = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    q = (
        select(LedgerTransaction)
        .where(LedgerTransaction.project_id == project_id)
        .options(selectinload(LedgerTransaction.entries), selectinload(LedgerTransaction.period))
        .order_by(LedgerTransaction.transaction_number.desc())
        .limit(limit)
        .offset(offset)
    )
    if period_id is not None:
        q = q.where(LedgerTransaction.period_id == period_id)
    result = await db.execute(q)
    txns = result.scalars().unique().all()
    out = []
    for t in txns:
        data = LedgerTransactionResponse.model_validate(t)
        data.entries = [LedgerEntryResponse.model_validate(e) for e in t.entries]
        out.append(data)
    return out


@router.get("/transactions/{transaction_id}", response_model=LedgerTransactionResponse)
async def ledger_transaction_get(
    transaction_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    result = await db.execute(
        select(LedgerTransaction)
        .options(selectinload(LedgerTransaction.entries))
        .where(LedgerTransaction.id == transaction_id, LedgerTransaction.project_id == project_id)
    )
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    data = LedgerTransactionResponse.model_validate(txn)
    data.entries = [LedgerEntryResponse.model_validate(e) for e in txn.entries]
    return data
