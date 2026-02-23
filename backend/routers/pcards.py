from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.models.base import LedgerSourceType
from backend.models.pcard import PCardLine, PCardTransaction
from backend.schemas.pcard import PCardCreate, PCardResponse
from backend.auth import get_project_id_checked
from backend.services.ledger import create_ledger_transaction
from backend.services.period import assert_period_editable

router = APIRouter(prefix="/pcards", tags=["pcards"])


@router.get("", response_model=list[PCardResponse])
async def pcard_list(
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    result = await db.execute(
        select(PCardTransaction).where(PCardTransaction.project_id == project_id).order_by(PCardTransaction.created_at.desc()).options(selectinload(PCardTransaction.lines))
    )
    return [PCardResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=PCardResponse)
async def pcard_create(
    body: PCardCreate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    obj = PCardTransaction(
        project_id=project_id,
        vendor_id=body.vendor_id,
        transaction_date=body.transaction_date,
        amount=body.amount,
        description=body.description,
        card_last4=body.card_last4,
        tax_incentive_code=body.tax_incentive_code,
        flag_1099=body.flag_1099,
        status="draft",
    )
    db.add(obj)
    await db.flush()
    for i, line in enumerate(body.lines):
        db.add(PCardLine(
            pcard_transaction_id=obj.id,
            account_id=line.account_id,
            amount=line.amount,
            line_description=line.line_description,
            tax_incentive_code=line.tax_incentive_code,
            box_1099=line.box_1099,
            sort_order=i,
        ))
    await db.flush()
    await db.refresh(obj)
    await db.refresh(obj, ["lines"])
    return PCardResponse.model_validate(obj)


@router.get("/{txn_id}", response_model=PCardResponse)
async def pcard_get(
    txn_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    result = await db.execute(
        select(PCardTransaction).where(PCardTransaction.id == txn_id, PCardTransaction.project_id == project_id).options(selectinload(PCardTransaction.lines))
    )
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="P-card transaction not found")
    return PCardResponse.model_validate(obj)


@router.post("/{txn_id}/post")
async def pcard_post(
    txn_id: int,
    period_id: int,
    expense_account_id: int,
    liability_account_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """Post P-card: debit expense(s) from distribution lines, credit liability. If no lines, single debit to expense_account_id."""
    result = await db.execute(
        select(PCardTransaction).where(PCardTransaction.id == txn_id, PCardTransaction.project_id == project_id).options(selectinload(PCardTransaction.lines))
    )
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="P-card transaction not found")
    if obj.status != "draft":
        raise HTTPException(status_code=400, detail="Already posted")
    await assert_period_editable(db, period_id, project_id)
    if obj.lines:
        entries = []
        for line in obj.lines:
            entries.append({
                "account_id": line.account_id,
                "debit": line.amount,
                "credit": Decimal("0"),
                "line_description": line.line_description or obj.description,
                "tax_incentive_code": line.tax_incentive_code,
                "box_1099": line.box_1099,
            })
        entries.append({
            "account_id": liability_account_id,
            "debit": Decimal("0"),
            "credit": obj.amount,
            "line_description": obj.description,
            "tax_incentive_code": None,
            "box_1099": None,
        })
    else:
        tax_code = obj.tax_incentive_code
        box_1099 = 1 if obj.flag_1099 else None
        entries = [
            {"account_id": expense_account_id, "debit": obj.amount, "credit": Decimal("0"), "line_description": obj.description, "tax_incentive_code": tax_code, "box_1099": box_1099},
            {"account_id": liability_account_id, "debit": Decimal("0"), "credit": obj.amount, "line_description": obj.description, "tax_incentive_code": tax_code, "box_1099": box_1099},
        ]
    txn = await create_ledger_transaction(
        session=db,
        project_id=project_id,
        period_id=period_id,
        source_type=LedgerSourceType.PCARD,
        source_id=obj.id,
        description=obj.description,
        transaction_date=obj.transaction_date,
        entries=entries,
    )
    obj.ledger_transaction_id = txn.id
    obj.status = "posted"
    await db.flush()
    await db.refresh(obj)
    return {"ledger_transaction_id": txn.id, "transaction_number": txn.transaction_number}
