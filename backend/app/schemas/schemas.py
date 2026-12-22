from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str

class DepositRequest(BaseModel):
    receiver_phone: str = Field(min_length=1, max_length=32)
    receiver_email: Optional[str] = Field(default=None, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    slot_id: Optional[int] = Field(default=None, ge=1, description="Compartment to use; omitted = first free configured compartment")

class VerifyOtpRequest(BaseModel):
    otp: str = Field(pattern=r"^[0-9]{6}$")

class ForceOpenRequest(BaseModel):
    reason: str = Field(default="Admin service opening", max_length=300)

class LockerSlotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    slot_id: int
    status: str
    door: str
    lock: str
    package: bool
    vbat: float
    rssi: int
    last_update: int

class SystemLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    timestamp: datetime
    event_type: str
    slot_id: Optional[int]
    details: Optional[str]
