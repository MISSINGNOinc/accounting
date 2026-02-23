"""Schemas for budget and EFC report."""
from decimal import Decimal
from typing import List

from pydantic import BaseModel


class BudgetLineResponse(BaseModel):
    id: int
    project_id: int
    account_id: int
    amount: Decimal

    class Config:
        from_attributes = True


class BudgetLineUpsert(BaseModel):
    account_id: int
    amount: Decimal


class BudgetBulkUpsert(BaseModel):
    """Set or update budget amounts; one entry per account. Omitted accounts are left unchanged."""
    lines: List[BudgetLineUpsert]


class EfcReportRow(BaseModel):
    account_id: int
    code: str
    name: str
    account_type: str
    budget: str
    actual: str
    commitment: str
    efc: str
    variance: str
