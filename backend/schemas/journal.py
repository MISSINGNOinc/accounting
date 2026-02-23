from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel

from backend.schemas.ledger import LedgerEntryInput


class JournalEntryCreate(BaseModel):
    period_id: int
    reference: Optional[str] = None
    transaction_date: date
    description: str
    tax_incentive_code: Optional[str] = None
    flag_1099: bool = False
    entries: list[LedgerEntryInput]


class JournalEntryUpdate(BaseModel):
    reference: Optional[str] = None
    transaction_date: Optional[date] = None
    description: Optional[str] = None
    tax_incentive_code: Optional[str] = None
    flag_1099: Optional[bool] = None
    entries: Optional[list[LedgerEntryInput]] = None


class JournalEntryResponse(BaseModel):
    id: int
    ledger_transaction_id: Optional[int] = None
    reference: Optional[str] = None
    transaction_date: date
    description: str
    tax_incentive_code: Optional[str] = None
    flag_1099: bool
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
