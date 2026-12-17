from datetime import datetime  # type for created_at / updated_at
from typing import Optional  # Optional[str] = "a string OR None"

from pydantic import BaseModel, ConfigDict, Field  # BaseModel = parent of every schema; Field = extra rules


class DriverCreate(BaseModel):  # form for POST /drivers (create)
    name: str = Field(..., min_length=2, max_length=100)  # required (...), 2 to 100 chars
    phone: Optional[str] = Field(None, max_length=20)  # optional, default None, max 20 chars
    van_reg: Optional[str] = Field(None, max_length=10)  # optional, default None, max 10 chars
    email: Optional[str] = Field(None, max_length=120)  # optional, default None, max 120 chars


class DriverUpdate(BaseModel):  # form for PUT /drivers/{id} (update)
    name: Optional[str] = Field(None, min_length=2, max_length=100)  # all optional: send only what changes
    phone: Optional[str] = Field(None, max_length=20)
    van_reg: Optional[str] = Field(None, max_length=10)
    is_active: Optional[bool] = None  # can switch a driver on/off
    email: Optional[str] = Field(None, max_length=120)  # optional, default None, max 120 chars


class DriverResponse(BaseModel):  # what we SEND BACK to the user
    model_config = ConfigDict(from_attributes=True)  # allow reading from a DB object (driver.name)

    id: int
    name: str
    phone: Optional[str]  # may be None
    van_reg: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime  # NO is_deleted here → user never sees it
    email: Optional[str] = Field(None, max_length=120)  # optional, default None, max 120 chars
    welcome_sent_at: Optional[datetime] = (
        None  # filled by the Celery worker (Not in Create/Update: the user must not set this, only the worker.)
    )
