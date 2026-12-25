import base64
import json
import os
from pathlib import Path
from urllib.parse import quote
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

# Shared with the firmware build (firmware/cmake/cabinet_config.cmake).
ROOT = Path(__file__).resolve().parents[3]
CABINET_CONFIG_FILE = ROOT / "config" / "cabinet.json"

# Settings of the real, shared locker. Git-ignored; they win over backend/.env.
SHARED_ENV_FILE = os.environ.get("SHARED_ENV_FILE", str(ROOT / ".env.shared.local"))


def _configured_locker_count() -> int:
    return json.loads(CABINET_CONFIG_FILE.read_text(encoding="utf-8"))["locker_count"]


class Settings(BaseSettings):
    PROJECT_NAME: str = "Smart Locker Backend"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # PostgreSQL connection as shown by a hosting console. DB_HOST replaces DATABASE_URL.
    DB_HOST: Optional[str] = None
    DB_PORT: int = 5432
    DB_NAME: str = "defaultdb"
    DB_USER: str = ""
    DB_PASSWORD: str = ""
    DB_SSLMODE: str = "require"
    # SQLite file, or a PostgreSQL URL that then also holds the device ledger (DEVICE_DB is unused).
    DATABASE_URL: str = "sqlite:///./smart_locker.db"
    
    # JWT Authentication
    SECRET_KEY: str = "smart_locker_secret_key_hust_iot_2026_super_secure"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    
    # Device Configuration
    DEFAULT_DEVICE_ID: str = "smart-locker-01"
    # From config/cabinet.json; the TOTAL_SLOTS environment variable overrides it.
    TOTAL_SLOTS: int = Field(default_factory=_configured_locker_count, ge=1, le=4, validate_default=True)
    
    # MQTT Broker Configuration
    MQTT_BROKER_HOST: str = "127.0.0.1"
    MQTT_TLS: bool = False
    MQTT_CA_FILE: Optional[str] = None
    DEVICE_DB: str = "data/device.sqlite3"
    DEVICE_KEY_FILE: str = "data/device.key"
    DEVICE_KEY: Optional[str] = None  # content of DEVICE_KEY_FILE in base64, used instead of the file
    DEVICE_SNAPSHOT_MAX_AGE: int = 60
    DEVICE_DEMO_DEPOSIT: bool = False
    DEMO_EMAIL: bool = True
    MQTT_BROKER_PORT: int = 1883
    MQTT_USERNAME: Optional[str] = None
    MQTT_PASSWORD: Optional[str] = None
    MQTT_KEEPALIVE: int = 60
    # Same name on every backend that shares one PostgreSQL database; needs broker support for $share.
    MQTT_SHARED_GROUP: Optional[str] = Field(default=None, pattern=r"^[A-Za-z0-9_-]{1,32}$")
    
    # Gmail SMTP Configuration
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "your_email@gmail.com"
    SMTP_PASSWORD: str = "your_app_password"  # Google App Password (16 ký tự)
    ADMIN_EMAIL: str = "admin_locker@gmail.com"
    
    # Business Logic
    OTP_EXPIRE_HOURS: int = 24
    MAX_FAILED_ATTEMPTS: int = 3
    LOCKOUT_SECONDS: int = 120
    DEFAULT_UNLOCK_DURATION_MS: int = 3000
    ALARM_DURATION_MS: int = 5000

    @field_validator("DATABASE_URL")
    @classmethod
    def _postgres_scheme(cls, value: str) -> str:
        """Hosting consoles hand out postgres:// URLs; SQLAlchemy 2 no longer accepts that spelling."""
        return "postgresql://" + value.removeprefix("postgres://") if value.startswith("postgres://") else value

    @field_validator("DEVICE_KEY")
    @classmethod
    def _valid_key(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and len(base64.b64decode(value, validate=True)) < 32:
            raise ValueError("DEVICE_KEY must hold at least 32 bytes in base64")
        return value

    @model_validator(mode="after")
    def _database_from_parts(self) -> "Settings":
        if self.DB_HOST:
            self.DATABASE_URL = (f"postgresql://{quote(self.DB_USER, safe='')}:{quote(self.DB_PASSWORD, safe='')}"
                                 f"@{self.DB_HOST}:{self.DB_PORT}/{quote(self.DB_NAME, safe='')}?sslmode={self.DB_SSLMODE}")
        return self

    @model_validator(mode="after")
    def _shared_group_needs_postgres(self) -> "Settings":
        if self.MQTT_SHARED_GROUP and not self.uses_postgres:
            raise ValueError("MQTT_SHARED_GROUP needs a PostgreSQL DATABASE_URL shared by all backends")
        return self

    @property
    def uses_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql://")

    @property
    def ledger_target(self) -> str:
        return self.DATABASE_URL if self.uses_postgres else self.DEVICE_DB

    model_config = SettingsConfigDict(env_file=(".env", SHARED_ENV_FILE) if SHARED_ENV_FILE else ".env", env_file_encoding="utf-8", extra="allow")

settings = Settings()
