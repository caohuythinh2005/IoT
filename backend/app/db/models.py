from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.db.session import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="shipper", nullable=False)  # 'admin' or 'shipper'
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class DeviceRegistry(Base):
    __tablename__ = "device_registry"

    device_id = Column(String(50), primary_key=True, index=True)
    fw_ver = Column(String(20), nullable=True)
    total_slots = Column(Integer, default=4)
    ip = Column(String(50), nullable=True)
    mac = Column(String(50), nullable=True)
    last_heartbeat = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class LockerSlot(Base):
    __tablename__ = "locker_slots"

    slot_id = Column(Integer, primary_key=True, index=True)  # 1, 2, 3, 4
    status = Column(String(20), default="EMPTY", nullable=False)  # EMPTY, OCCUPIED, EXPIRED, FAULT, OPEN
    door = Column(String(10), default="CLOSED")  # OPEN, CLOSED
    lock = Column(String(10), default="LOCKED")  # LOCKED, UNLOCKED
    package = Column(Boolean, default=False)     # True if package detected by IR sensor
    vbat = Column(Float, default=12.0)           # Backup battery voltage
    rssi = Column(Integer, default=-60)          # Wi-Fi signal dBm
    last_update = Column(Integer, default=lambda: int(datetime.now(timezone.utc).timestamp()))

class PackageRecord(Base):
    __tablename__ = "package_records"

    id = Column(Integer, primary_key=True, index=True)
    slot_id = Column(Integer, ForeignKey("locker_slots.slot_id"), nullable=False)
    receiver_phone = Column(String(20), nullable=False)
    receiver_email = Column(String(100), nullable=True)
    otp = Column(String(10), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime, nullable=False)
    otp_used = Column(Boolean, default=False)
    failed_attempts = Column(Integer, default=0)

class SecurityState(Base):
    __tablename__ = "security_state"

    id = Column(Integer, primary_key=True, default=1)
    failed_attempts = Column(Integer, default=0)
    lockout_until = Column(DateTime, nullable=True)

class SystemLog(Base):
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    event_type = Column(String(50), nullable=False)  # e.g., DEPOSIT, PICKUP, FORCE_OPEN, BRUTE_FORCE, FAULT
    slot_id = Column(Integer, nullable=True)
    details = Column(Text, nullable=True)

class CabinetConfig(Base):
    """Physical layout of the one cabinet this backend serves (single row, id=1)."""
    __tablename__ = "cabinet_config"

    id = Column(Integer, primary_key=True, default=1)
    layout = Column(Text, nullable=False)  # JSON, validated by app.services.cabinet
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_by = Column(String(50), nullable=True)
