from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel

from backend.schemas.distribution_line import DistributionLineCreate, DistributionLineResponse


class PettyCashCreate(BaseModel):
    transaction_date: date
    amount: Decimal
    description: str
    tax_incentive_code: Optional[str] = None
    flag_1099: bool = False
    lines: List[DistributionLineCreate] = []


class PettyCashResponse(BaseModel):
    id: int
    ledger_transaction_id: Optional[int] = None
    transaction_date: date
    amount: Decimal
    description: str
    tax_incentive_code: Optional[str] = None
    flag_1099: bool
    status: str
    created_at: datetime
    lines: List[DistributionLineResponse] = []

    class Config:
        from_attributes = True
