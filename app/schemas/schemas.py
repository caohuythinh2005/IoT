from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# --- IoT Payload Schemas (Theo đúng bảng đặc tả) ---
class MetadataPayload(BaseModel):
    device_id: str
    fw_ver: str
    total_slots: int = 4
    ip: str
    mac: str

class TelemetryPayload(BaseModel):
    slot_id: int
    door: str  # "CLOSED" hoặc "OPEN"
    package: bool
    vbat: float
    rssi: int
    timestamp: int

class StatePayload(BaseModel):
    slot_id: int
    status: str  # "EMPTY", "OCCUPIED", "EXPIRED", "FAULT", "OPEN"
    lock: str    # "LOCKED" hoặc "UNLOCKED"
    otp_used: bool = False
    last_update: int

class CommandPayload(BaseModel):
    cmd: str  # "UNLOCK_SLOT", "TRIGGER_ALARM"
    slot_id: Optional[int] = None
    duration_ms: int = 3000
    req_id: str
    issued_by: str  # "USER_OTP", "SHIPPER_DEPOSIT", "ADMIN_FORCE_OPEN", "BRUTE_FORCE_ALERT"

class KeypadPayload(BaseModel):
    otp: str
    timestamp: Optional[int] = None

# --- REST API Schemas ---
class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str

class DepositRequest(BaseModel):
    receiver_phone: str
    receiver_email: Optional[str] = None

class DepositResponse(BaseModel):
    message: str
    slot_id: int
    receiver_phone: str
    receiver_email: Optional[str]
    otp: str
    created_at: datetime
    expires_at: datetime

class VerifyOtpRequest(BaseModel):
    otp: str

class ForceOpenRequest(BaseModel):
    reason: Optional[str] = "Admin force open"

class LockerSlotResponse(BaseModel):
    slot_id: int
    status: str
    door: str
    lock: str
    package: bool
    vbat: float
    rssi: int
    last_update: int

    class Config:
        from_attributes = True

class SystemLogResponse(BaseModel):
    id: int
    timestamp: datetime
    event_type: str
    slot_id: Optional[int]
    details: Optional[str]

    class Config:
        from_attributes = True
