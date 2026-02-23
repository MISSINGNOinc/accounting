from datetime import date, datetime
from decimal import Decimal
from typing import Optional


def decimal_to_str(d: Optional[Decimal]) -> Optional[str]:
    return str(d) if d is not None else None


class PeriodBase:
    name: str
    start_date: date
    end_date: date


class LedgerEntrySchema:
    account_id: int
    debit: Optional[Decimal] = None
    credit: Optional[Decimal] = None
    line_description: Optional[str] = None
