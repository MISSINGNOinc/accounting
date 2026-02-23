from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked, require_accountant
from backend.database import get_db
from backend.models.base import LedgerSourceType
from backend.models.journal import JournalEntry
from backend.schemas.journal import JournalEntryCreate, JournalEntryResponse
from backend.services.ledger import create_ledger_transaction
from backend.services.period import assert_period_editable

router = APIRouter(prefix="/journal", tags=["journal"])


@router.get("", response_model=list[JournalEntryResponse])
async def journal_list(
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    result = await db.execute(
        select(JournalEntry).where(JournalEntry.project_id == project_id).order_by(JournalEntry.created_at.desc())
    )
    return [JournalEntryResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=JournalEntryResponse)
async def journal_create(
    body: JournalEntryCreate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_accountant),
):
    await assert_period_editable(db, body.period_id, project_id)
    box_1099_default = 1 if body.flag_1099 else None
    entries_data = [
        {
            "account_id": e.account_id,
            "debit": e.debit or 0,
            "credit": e.credit or 0,
            "line_description": e.line_description,
            "tax_incentive_code": e.tax_incentive_code or body.tax_incentive_code,
            "box_1099": e.box_1099 if e.box_1099 is not None else box_1099_default,
        }
        for e in body.entries
    ]
    txn = await create_ledger_transaction(
        session=db,
        project_id=project_id,
        period_id=body.period_id,
        source_type=LedgerSourceType.JOURNAL,
        source_id=None,
        description=body.description,
        transaction_date=body.transaction_date,
        entries=entries_data,
    )
    je = JournalEntry(
        project_id=project_id,
        ledger_transaction_id=txn.id,
        reference=body.reference,
        transaction_date=body.transaction_date,
        description=body.description,
        tax_incentive_code=body.tax_incentive_code,
        flag_1099=body.flag_1099,
        status="posted",
    )
    db.add(je)
    await db.flush()
    txn.source_id = je.id
    await db.refresh(je)
    return JournalEntryResponse.model_validate(je)


@router.get("/{je_id}", response_model=JournalEntryResponse)
async def journal_get(je_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(JournalEntry).where(JournalEntry.id == je_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return JournalEntryResponse.model_validate(obj)
