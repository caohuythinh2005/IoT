"""Cabinet layout: read by every signed-in user, changed by admins."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.db.models import SystemLog
from app.db.session import get_db
from app.services import cabinet

router = APIRouter(prefix="/cabinet", tags=["Cabinet layout"])


@router.get("", response_model=cabinet.CabinetResponse)
def get_cabinet(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return cabinet.load(db)


@router.put("", response_model=cabinet.CabinetResponse)
def put_cabinet(layout: cabinet.CabinetLayout, db: Session = Depends(get_db), admin=Depends(require_admin)):
    db.add(SystemLog(event_type="CABINET_UPDATED", details=f"{admin.username}: {layout.name}, "
                     f"{layout.rows}x{layout.columns}, {len(layout.compartments)} compartments"))
    return cabinet.save(db, layout, admin.username)
