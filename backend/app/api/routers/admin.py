from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import DeviceRegistry, SystemLog
from app.api.deps import require_admin
from app.core.config import settings

router = APIRouter(prefix="/admin", tags=["Admin Operations"])

@router.get("/device")
def device(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return db.get(DeviceRegistry, settings.DEFAULT_DEVICE_ID)

@router.get("/logs")
def logs(limit: int = 50, db: Session = Depends(get_db), admin=Depends(require_admin)):
    return db.query(SystemLog).order_by(SystemLog.id.desc()).limit(max(1,min(limit,500))).all()

@router.post("/alarm", deprecated=True)
def alarm(admin=Depends(require_admin)):
    raise HTTPException(501, "Standalone alarm commands are not supported by firmware schema v4")

@router.post("/reset-lockout", deprecated=True)
def reset_lockout(admin=Depends(require_admin)):
    raise HTTPException(501, "Remote lockout reset is not supported; wait for the security timeout")
