from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import time
import uuid
from app.db.session import get_db
from app.db.models import LockerSlot, SystemLog
from app.schemas.schemas import LockerSlotResponse, ForceOpenRequest
from app.api.deps import get_current_user, require_admin
from app.services.mqtt_service import mqtt_manager
from app.core.config import settings

router = APIRouter(prefix="/lockers", tags=["Lockers (Digital Twin)"])

@router.get("", response_model=List[LockerSlotResponse])
def get_all_lockers(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(LockerSlot).order_by(LockerSlot.slot_id).all()

@router.get("/{slot_id}", response_model=LockerSlotResponse)
def get_locker_by_id(slot_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    slot = db.get(LockerSlot, slot_id)
    if not slot:
        raise HTTPException(404, "Compartment not found")
    return slot

@router.post("/{slot_id}/force-open", status_code=202)
def force_open_locker(slot_id: int, req: ForceOpenRequest, db: Session = Depends(get_db), admin_user=Depends(require_admin)):
    if not 1 <= slot_id <= settings.TOTAL_SLOTS:
        raise HTTPException(404, "Compartment not found")
    gateway = mqtt_manager.initialize()
    if not gateway.auth.device_live():
        raise HTTPException(503, "Tủ đang mất kết nối, chưa gửi lệnh")
    command = {"id":uuid.uuid4().hex, "op":"admin_open", "locker":slot_id, "expires_at":gateway.auth.device_now()+10}
    gateway.auth.add_admin_command(command["id"], slot_id)
    try:
        mqtt_manager.publish_command(settings.DEFAULT_DEVICE_ID, command)
    except RuntimeError:
        raise HTTPException(503, "MQTT broker is unavailable")
    db.add(SystemLog(event_type="ADMIN_OPEN_REQUESTED", slot_id=slot_id,
        details=f"Requested by {admin_user.username}: {req.reason}; command={command['id']}"))
    db.commit()
    return {"message":"Service opening requested; awaiting device result", "slot_id":slot_id, "command_id":command["id"]}
