"""Authenticated deposit API. Pickup authorization originates at the device."""
from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import require_shipper_or_admin
from app.schemas.schemas import DepositRequest, VerifyOtpRequest
from app.services.mqtt_service import mqtt_manager
from app.core.config import settings

router = APIRouter(prefix="/packages", tags=["Packages & OTP Management"])

@router.post("/deposit", status_code=202)
def deposit_package(req: DepositRequest, shipper=Depends(require_shipper_or_admin)):
    if not req.receiver_email and not settings.DEVICE_DEMO_DEPOSIT:
        raise HTTPException(422, "A recipient email is required for code delivery")
    if not mqtt_manager.client.is_connected():
        raise HTTPException(503, "MQTT broker is unavailable")
    command = mqtt_manager.initialize().auth.issue_deposit(phone=req.receiver_phone, email=req.receiver_email)
    if command is None:
        raise HTTPException(409, "No available compartment in a recent live device snapshot")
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
