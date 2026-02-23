from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked, require_accountant
from backend.database import get_db
from backend.models.base import ChartOfAccounts
from backend.schemas.coa import (
    ChartOfAccountsCreate,
    ChartOfAccountsResponse,
    ChartOfAccountsUpdate,
)

router = APIRouter(prefix="/chart-of-accounts", tags=["chart-of-accounts"])


@router.get("", response_model=list[ChartOfAccountsResponse])
async def coa_list(
    active_only: bool = False,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    q = select(ChartOfAccounts).where(ChartOfAccounts.project_id == project_id).order_by(ChartOfAccounts.code)
    if active_only:
        q = q.where(ChartOfAccounts.active == True)
    result = await db.execute(q)
    return [ChartOfAccountsResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=ChartOfAccountsResponse)
async def coa_create(
    body: ChartOfAccountsCreate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    obj = ChartOfAccounts(
        project_id=project_id,
        code=body.code,
        name=body.name,
        account_type=body.account_type,
        description=body.description,
        active=body.active,
    )
    db.add(obj)
    await db.flush()
    await db.refresh(obj)
    return ChartOfAccountsResponse.model_validate(obj)


@router.get("/{account_id}", response_model=ChartOfAccountsResponse)
async def coa_get(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    result = await db.execute(select(ChartOfAccounts).where(ChartOfAccounts.id == account_id, ChartOfAccounts.project_id == project_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
    return ChartOfAccountsResponse.model_validate(obj)


@router.patch("/{account_id}", response_model=ChartOfAccountsResponse)
async def coa_update(
    account_id: int,
    body: ChartOfAccountsUpdate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_accountant),
):
    result = await db.execute(select(ChartOfAccounts).where(ChartOfAccounts.id == account_id, ChartOfAccounts.project_id == project_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.flush()
    await db.refresh(obj)
    return ChartOfAccountsResponse.model_validate(obj)


@router.delete("/{account_id}", status_code=204)
async def coa_delete(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_accountant),
):
    result = await db.execute(select(ChartOfAccounts).where(ChartOfAccounts.id == account_id, ChartOfAccounts.project_id == project_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
    await db.delete(obj)
    return None
