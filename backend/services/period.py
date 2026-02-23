"""
Period service: production always has a current period (starts in Period 1).
Closing the current period sets its end date to close time and creates the next consecutive period.
No manual period creation, naming, or start/end selection.
"""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.base import AccountingPeriod
from backend.models.project import Project


async def ensure_current_period(session: AsyncSession, project_id: int) -> None:
    """
    Ensure the project has an open period. If none, create Period 1 (or the next after last closed).
    Called before get_current_period and when listing so the project always has a current period.
    """
    open_result = await session.execute(
        select(AccountingPeriod)
        .where(
            AccountingPeriod.project_id == project_id,
            AccountingPeriod.is_closed.is_(False),
        )
        .limit(1)
    )
    if open_result.scalar_one_or_none() is not None:
        return
    # No open period: create Period 1 or next consecutive
    list_result = await session.execute(
        select(AccountingPeriod)
        .where(AccountingPeriod.project_id == project_id)
        .order_by(AccountingPeriod.start_date.desc())
    )
    last = list_result.scalars().first()
    if last is None:
        # No periods: create Period 1; start = project creation date
        proj_result = await session.execute(select(Project).where(Project.id == project_id))
        proj = proj_result.scalar_one_or_none()
        start = proj.created_at.date() if proj and proj.created_at else date.today()
        period = AccountingPeriod(
            project_id=project_id,
            name="Period 1",
            start_date=start,
            end_date=start,
        )
    else:
        # All closed: create next period; start = day after last period end
        next_num = (
            await session.execute(
                select(AccountingPeriod).where(AccountingPeriod.project_id == project_id)
            )
        ).scalars().all()
        next_num = len(next_num) + 1
        start = last.end_date + timedelta(days=1)
        period = AccountingPeriod(
            project_id=project_id,
            name=f"Period {next_num}",
            start_date=start,
            end_date=start,
        )
    session.add(period)
    await session.flush()


async def get_period(
    session: AsyncSession, period_id: int, project_id: int | None = None
) -> AccountingPeriod | None:
    q = select(AccountingPeriod).where(AccountingPeriod.id == period_id)
    if project_id is not None:
        q = q.where(AccountingPeriod.project_id == project_id)
    result = await session.execute(q)
    return result.scalar_one_or_none()


async def assert_period_editable(
    session: AsyncSession, period_id: int, project_id: int | None = None
) -> AccountingPeriod:
    """
    Raises PermissionError if period is soft-locked or closed.
    Use before creating or updating any ledger-related record in that period.
    When project_id is provided, validates the period belongs to that project.
    """
    period = await get_period(session, period_id, project_id)
    if not period:
        raise ValueError("Period not found")
    if period.is_closed:
        raise PermissionError("Period is closed; no changes allowed.")
    if period.is_soft_locked:
        raise PermissionError("Period is soft-locked; no changes allowed until unlock.")
    return period


async def list_periods(session: AsyncSession, project_id: int):
    """List all periods for the project in chronological order (Period 1, 2, 3, …). Ensures current period exists."""
    await ensure_current_period(session, project_id)
    result = await session.execute(
        select(AccountingPeriod)
        .where(AccountingPeriod.project_id == project_id)
        .order_by(AccountingPeriod.start_date.asc())
    )
    return result.scalars().all()


async def get_current_period(
    session: AsyncSession, project_id: int
) -> AccountingPeriod | None:
    """
    The current (open) period. Ensures one exists (Period 1 or next after last closed), then returns it.
    """
    await ensure_current_period(session, project_id)
    result = await session.execute(
        select(AccountingPeriod)
        .where(
            AccountingPeriod.project_id == project_id,
            AccountingPeriod.is_closed.is_(False),
        )
        .order_by(AccountingPeriod.start_date.asc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def create_period(
    session: AsyncSession, project_id: int, name: str, start_date: date, end_date: date
) -> AccountingPeriod:
    if start_date >= end_date:
        raise ValueError("start_date must be before end_date")
    period = AccountingPeriod(project_id=project_id, name=name, start_date=start_date, end_date=end_date)
    session.add(period)
    await session.flush()
    return period


async def soft_lock_period(
    session: AsyncSession, period_id: int, project_id: int | None = None
) -> AccountingPeriod:
    period = await get_period(session, period_id, project_id)
    if not period:
        raise ValueError("Period not found")
    if period.is_closed:
        raise PermissionError("Period is already closed.")
    period.is_soft_locked = True
    await session.flush()
    return period


async def close_period(
    session: AsyncSession, period_id: int, project_id: int | None = None
) -> AccountingPeriod:
    """Close the period as of now and create the next consecutive period (Period N+1)."""
    period = await get_period(session, period_id, project_id)
    if not period:
        raise ValueError("Period not found")
    if period.is_closed:
        raise PermissionError("Period is already closed.")
    now = datetime.now(timezone.utc)
    period.end_date = now.date()
    period.is_closed = True
    period.closed_at = now
    period.is_soft_locked = True  # keep consistent for any code that checks
    await session.flush()
    # Create next period: start = day after this period's end
    count_result = await session.execute(
        select(AccountingPeriod).where(AccountingPeriod.project_id == period.project_id)
    )
    next_num = len(count_result.scalars().all()) + 1
    next_start = period.end_date + timedelta(days=1)
    next_period = AccountingPeriod(
        project_id=period.project_id,
        name=f"Period {next_num}",
        start_date=next_start,
        end_date=next_start,
    )
    session.add(next_period)
    await session.flush()
    return period


async def unlock_period(
    session: AsyncSession, period_id: int, project_id: int | None = None
) -> AccountingPeriod:
    period = await get_period(session, period_id, project_id)
    if not period:
        raise ValueError("Period not found")
    if period.is_closed:
        raise PermissionError("Cannot unlock a closed period.")
    period.is_soft_locked = False
    await session.flush()
    return period
