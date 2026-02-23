from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel

from backend.models.base import LedgerSourceType


class LedgerEntryInput(BaseModel):
    account_id: int
    debit: Optional[Decimal] = None
    credit: Optional[Decimal] = None
    line_description: Optional[str] = None
    tax_incentive_code: Optional[str] = None  # e.g. 2-char code
    box_1099: Optional[int] = None  # 1099 box number (e.g. 1, 2, 7)


class LedgerEntryResponse(BaseModel):
    id: int
    account_id: int
    debit: Decimal
    credit: Decimal
    line_description: Optional[str] = None
    tax_incentive_code: Optional[str] = None
    box_1099: Optional[int] = None

    class Config:
        from_attributes = True


class LedgerTransactionResponse(BaseModel):
    id: int
    transaction_number: int
    period_id: int
    source_type: LedgerSourceType
    source_id: Optional[int] = None
    description: str
    transaction_date: date
    created_at: datetime
    entries: list[LedgerEntryResponse] = []

    class Config:
        from_attributes = True
