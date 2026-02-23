from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked
from backend.database import get_db
from backend.schemas.periods import PeriodResponse
from backend.services.period import (
    close_period,
    get_current_period,
    list_periods,
)

router = APIRouter(prefix="/periods", tags=["periods"])


@router.get("", response_model=list[PeriodResponse])
async def periods_list(
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    periods = await list_periods(db, project_id)
    return [PeriodResponse.model_validate(p) for p in periods]


@router.get("/current", response_model=PeriodResponse | None)
async def period_current(
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """Current (open) period for the project. Production is always in a period (starts in period 1; closing advances to the next)."""
    period = await get_current_period(db, project_id)
    return PeriodResponse.model_validate(period) if period else None


@router.post("/{period_id}/close", response_model=PeriodResponse)
async def period_close(
    period_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    try:
        period = await close_period(db, period_id, project_id=project_id)
        await db.refresh(period)
        return PeriodResponse.model_validate(period)
    except ValueError:
        raise HTTPException(status_code=404, detail="Period not found")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
