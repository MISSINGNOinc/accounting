from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.bank import BankAccount
from backend.schemas.banks import (
    BankAccountCreate,
    BankAccountResponse,
    BankAccountUpdate,
)

router = APIRouter(prefix="/banks", tags=["banks"])


@router.get("", response_model=list[BankAccountResponse])
async def banks_list(active_only: bool = False, db: AsyncSession = Depends(get_db)):
    q = select(BankAccount).order_by(BankAccount.name)
    if active_only:
        q = q.where(BankAccount.active == True)
    result = await db.execute(q)
    return [BankAccountResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=BankAccountResponse)
async def bank_create(body: BankAccountCreate, db: AsyncSession = Depends(get_db)):
    obj = BankAccount(**body.model_dump())
    db.add(obj)
    await db.flush()
    await db.refresh(obj)
    return BankAccountResponse.model_validate(obj)


@router.get("/{bank_id}", response_model=BankAccountResponse)
async def bank_get(bank_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BankAccount).where(BankAccount.id == bank_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Bank account not found")
    return BankAccountResponse.model_validate(obj)


@router.patch("/{bank_id}", response_model=BankAccountResponse)
async def bank_update(
    bank_id: int, body: BankAccountUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(BankAccount).where(BankAccount.id == bank_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Bank account not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.flush()
    await db.refresh(obj)
    return BankAccountResponse.model_validate(obj)


@router.delete("/{bank_id}", status_code=204)
async def bank_delete(bank_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BankAccount).where(BankAccount.id == bank_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Bank account not found")
    await db.delete(obj)
    return None
