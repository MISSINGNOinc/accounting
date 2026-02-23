from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class PeriodCreate(BaseModel):
    name: str
    start_date: date
    end_date: date


class PeriodResponse(BaseModel):
    id: int
    name: str
    start_date: date
    end_date: date
    is_soft_locked: bool
    is_closed: bool
    closed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
