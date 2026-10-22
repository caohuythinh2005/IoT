import random
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from typing import List
from app.db.session import get_db
from app.db.models import LockerSlot, PackageRecord, SystemLog, User, SecurityState
from app.schemas.schemas import DepositRequest, DepositResponse, VerifyOtpRequest
from app.api.deps import require_shipper_or_admin, get_current_user
from app.services.mqtt_service import mqtt_manager
from app.services.email_service import send_otp_email, send_brute_force_alert
from app.core.config import settings

router = APIRouter(prefix="/packages", tags=["Packages & OTP Management"])

def generate_otp() -> str:
    """Sinh mã OTP ngẫu nhiên đúng 6 chữ số."""
    return f"{random.randint(100000, 999999)}"

@router.post("/deposit", response_model=DepositResponse)
async def deposit_package(
    req: DepositRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    shipper: User = Depends(require_shipper_or_admin)
):
    """
    Shipper gửi hàng:
    1. Tự động tìm ngăn tủ trống (EMPTY).
    2. Gửi lệnh MQTT mở ngăn tủ để Shipper đặt hàng vào.
    3. Sinh mã OTP 6 số ngẫu nhiên (hạn 24 giờ).
    4. Gửi OTP qua Gmail SMTP tới người nhận.
    """
    # 1. Tìm ngăn trống phù hợp
    empty_slot = db.query(LockerSlot).filter(LockerSlot.status == "EMPTY").first()
    if not empty_slot:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tất cả các ngăn tủ hiện đã đầy, không còn ngăn trống!"
        )

    slot_id = empty_slot.slot_id
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=settings.OTP_EXPIRE_HOURS)
    otp = generate_otp()

    # 2. Tạo bản ghi giao dịch bưu kiện
    new_package = PackageRecord(
        slot_id=slot_id,
        receiver_phone=req.receiver_phone,
        receiver_email=req.receiver_email,
        otp=otp,
        created_at=now,
        expires_at=expires_at,
        otp_used=False,
        failed_attempts=0
    )
    db.add(new_package)

    # 3. Mở chốt điện ngăn tủ để Shipper bỏ đồ vào
    cmd = {
        "cmd": "UNLOCK_SLOT",
        "slot_id": slot_id,
        "duration_ms": settings.DEFAULT_UNLOCK_DURATION_MS,
        "req_id": f"CMD_DEP_{int(now.timestamp())}",
        "issued_by": "SHIPPER_DEPOSIT"
    }
    mqtt_manager.publish_command(settings.DEFAULT_DEVICE_ID, cmd)

    empty_slot.lock = "UNLOCKED"
    empty_slot.status = "OPEN"

    log = SystemLog(
        event_type="DEPOSIT_INITIATED",
        slot_id=slot_id,
        details=f"Shipper '{shipper.username}' deposited package for phone {req.receiver_phone}. OTP generated."
    )
    db.add(log)
    db.commit()
    db.refresh(new_package)

    # 4. Gửi OTP qua Gmail nếu có email
    if req.receiver_email:
        background_tasks.add_task(
            send_otp_email,
            req.receiver_email,
            otp,
            slot_id,
            expires_at.strftime("%Y-%m-%d %H:%M:%S")
        )

    return DepositResponse(
        message=f"Đã gán và mở ngăn #{slot_id} cho Shipper gửi hàng thành công!",
        slot_id=slot_id,
        receiver_phone=req.receiver_phone,
        receiver_email=req.receiver_email,
        otp=otp,
        created_at=now,
        expires_at=expires_at
    )

@router.post("/verify-otp")
async def verify_otp_endpoint(
    req: VerifyOtpRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Xác thực mã OTP thông qua HTTP API (tương đương với khách nhập từ bàn phím)."""
    otp_input = req.otp.strip()
    sec = db.query(SecurityState).filter(SecurityState.id == 1).first()
    now = datetime.now(timezone.utc)

    # 1. Kiểm tra lockout
    if sec and sec.lockout_until and sec.lockout_until.replace(tzinfo=timezone.utc) > now:
        remaining = int((sec.lockout_until.replace(tzinfo=timezone.utc) - now).total_seconds())
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Bàn phím đang bị tạm khóa do nhập sai nhiều lần. Vui lòng chờ {remaining} giây."
        )

    # 2. Tìm mã OTP
    package = db.query(PackageRecord).filter(
        PackageRecord.otp == otp_input,
        PackageRecord.otp_used == False,
        PackageRecord.expires_at > now
    ).first()

    if package:
        if sec:
            sec.failed_attempts = 0
            sec.lockout_until = None

        # Gửi lệnh mở chốt
        cmd = {
            "cmd": "UNLOCK_SLOT",
            "slot_id": package.slot_id,
            "duration_ms": settings.DEFAULT_UNLOCK_DURATION_MS,
            "req_id": f"CMD_API_OTP_{int(now.timestamp())}",
            "issued_by": "USER_OTP"
        }
        mqtt_manager.publish_command(settings.DEFAULT_DEVICE_ID, cmd)

        slot = db.query(LockerSlot).filter(LockerSlot.slot_id == package.slot_id).first()
        if slot:
            slot.lock = "UNLOCKED"
            slot.status = "OPEN"

        log = SystemLog(
            event_type="CORRECT_OTP",
            slot_id=package.slot_id,
            details=f"Valid OTP verified via API for slot #{package.slot_id}."
        )
        db.add(log)
        db.commit()

        return {
            "success": True,
            "message": f"Mã OTP chính xác! Đã mở ngăn #{package.slot_id}.",
            "slot_id": package.slot_id
        }

    else:
        if sec:
            sec.failed_attempts += 1
            if sec.failed_attempts >= settings.MAX_FAILED_ATTEMPTS:
                sec.lockout_until = now + timedelta(seconds=settings.LOCKOUT_SECONDS)

                alarm_cmd = {
                    "cmd": "TRIGGER_ALARM",
                    "duration_ms": settings.ALARM_DURATION_MS,
                    "req_id": f"CMD_ALARM_{int(now.timestamp())}",
                    "issued_by": "BRUTE_FORCE_ALERT"
                }
                mqtt_manager.publish_command(settings.DEFAULT_DEVICE_ID, alarm_cmd)

                background_tasks.add_task(send_brute_force_alert, sec.failed_attempts)

                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Nhập sai quá {settings.MAX_FAILED_ATTEMPTS} lần! Bàn phím bị khóa trong {settings.LOCKOUT_SECONDS} giây và đã báo động Admin."
                )

            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Mã OTP không hợp lệ hoặc đã hết hạn! (Lần sai {sec.failed_attempts}/{settings.MAX_FAILED_ATTEMPTS})"
            )

@router.get("/active")
def get_active_packages(
    db: Session = Depends(get_db),
    admin: User = Depends(require_shipper_or_admin)
):
    """Xem danh sách các bưu kiện đang chờ nhận."""
    now = datetime.now(timezone.utc)
    return db.query(PackageRecord).filter(
        PackageRecord.otp_used == False,
        PackageRecord.expires_at > now
    ).all()
