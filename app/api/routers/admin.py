from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone
from app.db.session import get_db
from app.db.models import DeviceRegistry, SystemLog, SecurityState, User
from app.schemas.schemas import SystemLogResponse
from app.api.deps import require_admin
from app.services.mqtt_service import mqtt_manager
from app.core.config import settings

router = APIRouter(prefix="/admin", tags=["Admin Operations"])

@router.get("/device")
def get_device_info(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Lấy thông tin Device Registry phần cứng (IP, MAC, firmware version, heartbeat)."""
    dev = db.query(DeviceRegistry).filter(DeviceRegistry.device_id == settings.DEFAULT_DEVICE_ID).first()
    if not dev:
        raise HTTPException(status_code=404, detail="Chưa có thiết bị đăng ký")
    return dev

@router.get("/logs", response_model=List[SystemLogResponse])
def get_system_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Xem nhật ký hệ thống (mở tủ, gửi đồ, nhập sai, brute-force)."""
    return db.query(SystemLog).order_by(SystemLog.id.desc()).limit(limit).all()

@router.post("/alarm")
def trigger_alarm_manual(
    duration_ms: int = 5000,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Admin kích hoạt còi báo động khẩn cấp bằng tay."""
    cmd = {
        "cmd": "TRIGGER_ALARM",
        "duration_ms": duration_ms,
        "req_id": f"CMD_MANUAL_ALARM_{int(datetime.now(timezone.utc).timestamp())}",
        "issued_by": f"ADMIN_{admin.username}"
    }
    mqtt_manager.publish_command(settings.DEFAULT_DEVICE_ID, cmd)

    log = SystemLog(
        event_type="MANUAL_ALARM",
        details=f"Admin '{admin.username}' triggered alarm for {duration_ms}ms"
    )
    db.add(log)
    db.commit()

    return {"message": "Đã gửi lệnh kích hoạt còi báo động", "duration_ms": duration_ms}

@router.post("/reset-lockout")
def reset_lockout(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Admin mở khóa cưỡng bức trạng thái Brute-force lockout."""
    sec = db.query(SecurityState).filter(SecurityState.id == 1).first()
    if sec:
        sec.failed_attempts = 0
        sec.lockout_until = None
        db.commit()

    log = SystemLog(
        event_type="RESET_LOCKOUT",
        details=f"Admin '{admin.username}' manually reset lockout state."
    )
    db.add(log)
    db.commit()

    return {"message": "Đã đặt lại trạng thái bảo mật bàn phím thành công."}
