from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.employee import Employee
from backend.schemas.employees import (
    EmployeeCreate,
    EmployeeResponse,
    EmployeeUpdate,
)

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=list[EmployeeResponse])
async def employees_list(active_only: bool = False, db: AsyncSession = Depends(get_db)):
    q = select(Employee).order_by(Employee.name)
    if active_only:
        q = q.where(Employee.active == True)
    result = await db.execute(q)
    return [EmployeeResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=EmployeeResponse)
async def employee_create(body: EmployeeCreate, db: AsyncSession = Depends(get_db)):
    obj = Employee(**body.model_dump())
    db.add(obj)
    await db.flush()
    await db.refresh(obj)
    return EmployeeResponse.model_validate(obj)


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def employee_get(employee_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Employee not found")
    return EmployeeResponse.model_validate(obj)


@router.patch("/{employee_id}", response_model=EmployeeResponse)
async def employee_update(
    employee_id: int, body: EmployeeUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Employee not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.flush()
    await db.refresh(obj)
    return EmployeeResponse.model_validate(obj)


@router.delete("/{employee_id}", status_code=204)
async def employee_delete(employee_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Employee not found")
    await db.delete(obj)
    return None
