from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone
from app.db.session import get_db
from app.db.models import LockerSlot, User, SystemLog
from app.schemas.schemas import LockerSlotResponse, ForceOpenRequest
from app.api.deps import require_admin, get_current_user
from app.services.mqtt_service import mqtt_manager
from app.core.config import settings

router = APIRouter(prefix="/lockers", tags=["Lockers (Digital Twin)"])

@router.get("", response_model=List[LockerSlotResponse])
def get_all_lockers(db: Session = Depends(get_db)):
    """Lấy trạng thái thời gian thực của toàn bộ 4 ngăn tủ (Digital Twin)."""
    return db.query(LockerSlot).order_by(LockerSlot.slot_id).all()

@router.get("/{slot_id}", response_model=LockerSlotResponse)
def get_locker_by_id(slot_id: int, db: Session = Depends(get_db)):
    slot = db.query(LockerSlot).filter(LockerSlot.slot_id == slot_id).first()
    if not slot:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy ngăn tủ #{slot_id}")
    return slot

@router.post("/{slot_id}/force-open")
def force_open_locker(
    slot_id: int,
    req: ForceOpenRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin)
):
    """Admin mở cưỡng bức ngăn tủ bất kỳ (dành cho xử lý hàng quá hạn/bỏ quên)."""
    slot = db.query(LockerSlot).filter(LockerSlot.slot_id == slot_id).first()
    if not slot:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy ngăn tủ #{slot_id}")

    now = datetime.now(timezone.utc)
    cmd = {
        "cmd": "UNLOCK_SLOT",
        "slot_id": slot_id,
        "duration_ms": settings.DEFAULT_UNLOCK_DURATION_MS,
        "req_id": f"CMD_FORCE_{int(now.timestamp())}",
        "issued_by": "ADMIN_FORCE_OPEN"
    }

    # Gửi lệnh MQTT tới tủ
    mqtt_manager.publish_command(settings.DEFAULT_DEVICE_ID, cmd)

    slot.lock = "UNLOCKED"
    slot.status = "OPEN"

    log = SystemLog(
        event_type="FORCE_OPEN",
        slot_id=slot_id,
        details=f"Admin '{admin_user.username}' force opened slot #{slot_id}. Reason: {req.reason}"
    )
    db.add(log)
    db.commit()

    return {
        "message": f"Đã gửi lệnh mở cưỡng bức ngăn #{slot_id} thành công",
        "slot_id": slot_id,
        "req_id": cmd["req_id"]
    }
