from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel

from backend.schemas.distribution_line import DistributionLineCreate, DistributionLineResponse


class InvoiceCreate(BaseModel):
    vendor_id: int
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    effective_date: Optional[date] = None
    amount: Decimal
    tax_incentive_code: Optional[str] = None
    flag_1099: bool = False
    description: Optional[str] = None
    purchase_order_id: Optional[int] = None
    lines: List[DistributionLineCreate] = []


class InvoiceUpdate(BaseModel):
    invoice_number: Optional[str] = None
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    effective_date: Optional[date] = None
    amount: Optional[Decimal] = None
    tax_incentive_code: Optional[str] = None
    flag_1099: Optional[bool] = None
    description: Optional[str] = None
    is_urgent: Optional[bool] = None
    purchase_order_id: Optional[int] = None
    lines: Optional[List[DistributionLineCreate]] = None


class InvoicePostBody(BaseModel):
    """When lines exist, expense_account_id is ignored; when no lines, single debit to expense_account_id."""
    period_id: int
    expense_account_id: int
    ap_account_id: int


class InvoiceReverseBody(BaseModel):
    """Period in which to post the reversal transaction."""
    period_id: int


class InvoiceResponse(BaseModel):
    id: int
    vendor_id: int
    ledger_transaction_id: Optional[int] = None
    transaction_number: Optional[int] = None
    purchase_order_id: Optional[int] = None
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    effective_date: Optional[date] = None
    amount: Decimal
    tax_incentive_code: Optional[str] = None
    flag_1099: bool
    description: Optional[str] = None
    status: str
    posted_at: Optional[datetime] = None
    is_urgent: bool = False
    payment_id: Optional[int] = None
    payment_date: Optional[date] = None
    created_at: datetime
    updated_at: datetime
    lines: List[DistributionLineResponse] = []

    class Config:
        from_attributes = True
