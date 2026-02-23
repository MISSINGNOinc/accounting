from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class VendorCreate(BaseModel):
    name: str
    ein: Optional[str] = None
    w9_name: Optional[str] = None
    w9_address: Optional[str] = None
    w9_city: Optional[str] = None
    w9_state: Optional[str] = None
    w9_zip: Optional[str] = None
    default_1099: bool = False
    notes: Optional[str] = None
    active: bool = True


class VendorUpdate(BaseModel):
    name: Optional[str] = None
    ein: Optional[str] = None
    w9_name: Optional[str] = None
    w9_address: Optional[str] = None
    w9_city: Optional[str] = None
    w9_state: Optional[str] = None
    w9_zip: Optional[str] = None
    default_1099: Optional[bool] = None
    notes: Optional[str] = None
    active: Optional[bool] = None


class VendorResponse(BaseModel):
    id: int
    name: str
    ein: Optional[str] = None
    w9_name: Optional[str] = None
    w9_address: Optional[str] = None
    w9_city: Optional[str] = None
    w9_state: Optional[str] = None
    w9_zip: Optional[str] = None
    w9_signed_at: Optional[datetime] = None
    default_1099: bool
    notes: Optional[str] = None
    active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
