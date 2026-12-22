from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import DeviceRegistry, SystemLog
from app.api.deps import require_admin
from app.core.config import settings
from app.services.mqtt_service import mqtt_manager

router = APIRouter(prefix="/admin", tags=["Admin Operations"])

@router.get("/device")
def device(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return db.get(DeviceRegistry, settings.DEFAULT_DEVICE_ID)

@router.get("/connection")
def connection(db: Session = Depends(get_db), admin=Depends(require_admin)):
    """Backend-to-broker link and the device's last heartbeat, for the connection page."""
    device = db.get(DeviceRegistry, settings.DEFAULT_DEVICE_ID)
    heartbeat = device.last_heartbeat if device else None
    age = None
    if heartbeat:
        stamp = heartbeat if heartbeat.tzinfo else heartbeat.replace(tzinfo=timezone.utc)
        age = max(0, int((datetime.now(timezone.utc) - stamp).total_seconds()))
    return {"broker_host": settings.MQTT_BROKER_HOST, "broker_port": settings.MQTT_BROKER_PORT,
            "broker_tls": settings.MQTT_TLS, "mqtt_connected": mqtt_manager.client.is_connected(),
            "device_id": settings.DEFAULT_DEVICE_ID, "schema_version": 4,
            "last_heartbeat": heartbeat.isoformat() if heartbeat else None, "heartbeat_age_s": age,
            "device_online": age is not None and age <= 3 * settings.DEVICE_SNAPSHOT_MAX_AGE // 2}

@router.get("/logs")
def logs(limit: int = 50, db: Session = Depends(get_db), admin=Depends(require_admin)):
    return db.query(SystemLog).order_by(SystemLog.id.desc()).limit(max(1,min(limit,500))).all()

@router.post("/alarm", deprecated=True)
def alarm(admin=Depends(require_admin)):
    raise HTTPException(501, "Standalone alarm commands are not supported by firmware schema v4")

@router.post("/reset-lockout", deprecated=True)
def reset_lockout(admin=Depends(require_admin)):
    raise HTTPException(501, "Remote lockout reset is not supported; wait for the security timeout")
