from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class EmployeeCreate(BaseModel):
    employee_id: str
    name: str
    department: Optional[str] = None
    notes: Optional[str] = None
    active: bool = True


class EmployeeUpdate(BaseModel):
    employee_id: Optional[str] = None
    name: Optional[str] = None
    department: Optional[str] = None
    notes: Optional[str] = None
    active: Optional[bool] = None


class EmployeeResponse(BaseModel):
    id: int
    employee_id: str
    name: str
    department: Optional[str] = None
    notes: Optional[str] = None
    active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
