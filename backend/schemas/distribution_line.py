"""Shared schema for distribution lines (invoice, petty cash, PO, p-card)."""
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class DistributionLineCreate(BaseModel):
    """One line: account to debit and amount. purchase_order_line_id links invoice line to PO line for relief."""
    account_id: int
    amount: Decimal
    line_description: Optional[str] = None
    tax_incentive_code: Optional[str] = None
    box_1099: Optional[int] = None
    purchase_order_line_id: Optional[int] = None


class DistributionLineResponse(BaseModel):
    id: int
    account_id: int
    amount: Decimal
    line_description: Optional[str] = None
    tax_incentive_code: Optional[str] = None
    box_1099: Optional[int] = None
    sort_order: int = 0
    purchase_order_line_id: Optional[int] = None
    amount_relieved: Optional[Decimal] = None  # PO lines only

    class Config:
        from_attributes = True
