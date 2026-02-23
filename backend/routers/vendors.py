from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.vendor import Vendor
from backend.schemas.vendors import VendorCreate, VendorResponse, VendorUpdate

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("", response_model=list[VendorResponse])
async def vendors_list(active_only: bool = False, db: AsyncSession = Depends(get_db)):
    q = select(Vendor).order_by(Vendor.name)
    if active_only:
        q = q.where(Vendor.active == True)
    result = await db.execute(q)
    return [VendorResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=VendorResponse)
async def vendor_create(body: VendorCreate, db: AsyncSession = Depends(get_db)):
    obj = Vendor(**body.model_dump())
    db.add(obj)
    await db.flush()
    await db.refresh(obj)
    return VendorResponse.model_validate(obj)


@router.get("/{vendor_id}", response_model=VendorResponse)
async def vendor_get(vendor_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return VendorResponse.model_validate(obj)


@router.patch("/{vendor_id}", response_model=VendorResponse)
async def vendor_update(
    vendor_id: int, body: VendorUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Vendor not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.flush()
    await db.refresh(obj)
    return VendorResponse.model_validate(obj)


@router.delete("/{vendor_id}", status_code=204)
async def vendor_delete(vendor_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Vendor not found")
    await db.delete(obj)
    return None
