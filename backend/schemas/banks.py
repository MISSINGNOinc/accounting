from typing import Optional

from pydantic import BaseModel


class BankAccountCreate(BaseModel):
    name: str
    bank_name: str
    account_number_last4: str
    routing: Optional[str] = None
    ledger_account_id: Optional[int] = None
    active: bool = True


class BankAccountUpdate(BaseModel):
    name: Optional[str] = None
    bank_name: Optional[str] = None
    account_number_last4: Optional[str] = None
    routing: Optional[str] = None
    ledger_account_id: Optional[int] = None
    active: Optional[bool] = None


class BankAccountResponse(BaseModel):
    id: int
    name: str
    bank_name: str
    account_number_last4: str
    routing: Optional[str] = None
    ledger_account_id: Optional[int] = None
    active: bool

    class Config:
        from_attributes = True
