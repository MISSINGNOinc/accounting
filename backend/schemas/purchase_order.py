from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel

from backend.schemas.distribution_line import DistributionLineCreate, DistributionLineResponse


class PurchaseOrderCreate(BaseModel):
    vendor_id: int
    po_number: str
    order_date: date
    amount: Decimal
    tax_incentive_code: Optional[str] = None
    flag_1099: bool = False
    description: Optional[str] = None
    lines: List[DistributionLineCreate] = []


class PurchaseOrderResponse(BaseModel):
    id: int
    vendor_id: int
    ledger_transaction_id: Optional[int] = None
    po_number: str
    order_date: date
    amount: Decimal
    tax_incentive_code: Optional[str] = None
    flag_1099: bool
    description: Optional[str] = None
    status: str
    approval_status: str = "draft"
    current_approval_step: int = 0
    approval_workflow_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    lines: List[DistributionLineResponse] = []

    class Config:
        from_attributes = True
