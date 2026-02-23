from typing import Optional

from pydantic import BaseModel

from backend.models.base import AccountType


class ChartOfAccountsCreate(BaseModel):
    code: str
    name: str
    account_type: AccountType
    description: Optional[str] = None
    active: bool = True


class ChartOfAccountsUpdate(BaseModel):
    name: Optional[str] = None
    account_type: Optional[AccountType] = None
    description: Optional[str] = None
    active: Optional[bool] = None


class ChartOfAccountsResponse(BaseModel):
    id: int
    code: str
    name: str
    account_type: AccountType
    description: Optional[str] = None
    active: bool

    class Config:
        from_attributes = True
