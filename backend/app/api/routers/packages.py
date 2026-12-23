"""Authenticated deposit API. Pickup authorization originates at the device."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import require_shipper_or_admin
from app.schemas.schemas import DepositRequest, VerifyOtpRequest
from app.services.mqtt_service import mqtt_manager
from app.core.config import settings
from app.db.session import get_db, SessionLocal
from app.device import audit, events
from app.services import cabinet

router = APIRouter(prefix="/packages", tags=["Packages & OTP Management"])

@router.post("/deposit", status_code=202)
def deposit_package(req: DepositRequest, shipper=Depends(require_shipper_or_admin), db: Session = Depends(get_db)):
    if not req.receiver_email and not settings.DEVICE_DEMO_DEPOSIT:
        raise HTTPException(422, "A recipient email is required for code delivery")
    configured = cabinet.slot_ids(db)
    if req.slot_id is not None and req.slot_id not in configured:
        raise HTTPException(422, f"Compartment {req.slot_id} is not part of the configured cabinet")
    if not mqtt_manager.client.is_connected():
        raise HTTPException(503, "MQTT broker is unavailable")
    auth = mqtt_manager.initialize().auth
    command = None
    for slot in [req.slot_id] if req.slot_id is not None else configured:
        command = auth.issue_deposit(selected=slot, phone=req.receiver_phone, email=req.receiver_email)
        if command:
            break
    if command is None:
        events.record(SessionLocal, audit.DEPOSIT_REFUSED, f"{shipper.username}: no free compartment",
                      slot_id=req.slot_id)
        raise HTTPException(409,f"Compartment {req.slot_id} is not free in a recent live device snapshot"
                            if req.slot_id is not None else
                            "No available compartment in a recent live device snapshot")
    events.record(SessionLocal, audit.DEPOSIT_REQUESTED,
                  f"{shipper.username} · #{audit.short(command['shipment_id'])}", slot_id=command["locker"])
    audit.shipments(SessionLocal, auth)
    try:
        mqtt_manager.publish_command(settings.DEFAULT_DEVICE_ID, command)
    except RuntimeError:
        raise HTTPException(503, {"message":"Delivery uncertain; reconcile before retrying",
                                  "shipment_id":command["shipment_id"], "command_id":command["id"]})
    return {"message":"Deposit requested; waiting for the device", "slot_id":command["locker"],
            "shipment_id":command["shipment_id"], "command_id":command["id"], "state":"pending"}

@router.post("/verify-otp", deprecated=True)
def verify_otp_endpoint(req: VerifyOtpRequest):
    raise HTTPException(409, "Enter the pickup code on the device keypad. Remote pickup is not enabled.")

@router.get("/active")
def get_active_packages(user=Depends(require_shipper_or_admin)):
    return [p for p in mqtt_manager.initialize().auth.packages() if p["state"] not in ("completed","cancelled")]

@router.get("/commands/{command_id}")
def get_command_result(command_id: str, user=Depends(require_shipper_or_admin)):
    return mqtt_manager.initialize().auth.command_result(command_id) or {"id":command_id, "result":"unknown_or_pending"}

@router.get("/{shipment_id}")
def get_package(shipment_id: str, user=Depends(require_shipper_or_admin)):
    """One shipment in any state, so a client can follow it past completion. Declared after /active."""
    for package in mqtt_manager.initialize().auth.packages():
        if package["shipment_id"] == shipment_id:
            return package
    raise HTTPException(404, "Shipment not found")
