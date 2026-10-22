import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.db.models import PackageRecord, LockerSlot, SystemLog
from app.services.mqtt_service import mqtt_manager
from app.api.routers import auth, lockers, packages, admin

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - [%(levelname)s] - %(name)s: %(message)s")
logger = logging.getLogger("main")

async def check_expired_packages_loop():
    """Background task định kỳ mỗi 60s kiểm tra các gói hàng quá hạn 24 giờ."""
    while True:
        try:
            await asyncio.sleep(60)
            db = SessionLocal()
            now = datetime.now(timezone.utc)
            # Tìm các package quá hạn chưa lấy
            expired_packages = db.query(PackageRecord).filter(
                PackageRecord.otp_used == False,
                PackageRecord.expires_at <= now
            ).all()

            for pkg in expired_packages:
                slot = db.query(LockerSlot).filter(LockerSlot.slot_id == pkg.slot_id).first()
                if slot and slot.status == "OCCUPIED":
                    slot.status = "EXPIRED"
                    log = SystemLog(
                        event_type="PACKAGE_EXPIRED",
                        slot_id=pkg.slot_id,
                        details=f"Package for phone {pkg.receiver_phone} expired after 24h. Slot #{pkg.slot_id} marked as EXPIRED."
                    )
                    db.add(log)
                    logger.warning(f"Slot #{pkg.slot_id} package expired!")
            db.commit()
            db.close()
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error checking expired packages: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Khởi động:
    logger.info("Initializing database...")
    init_db()

    # Khởi động MQTT
    loop = asyncio.get_running_loop()
    mqtt_manager.set_event_loop(loop)
    mqtt_manager.start()

    # Chạy background task kiểm tra hết hạn 24h
    expiry_task = asyncio.create_task(check_expired_packages_loop())

    yield

    # Dọn dẹp khi tắt app:
    expiry_task.cancel()
    mqtt_manager.stop()
    logger.info("Application shutdown complete.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Backend API & IoT MQTT Server cho Hệ thống tủ đồ thông minh (Smart Locker) - HUST",
    lifespan=lifespan
)

# Cấu hình CORS cho Web Dashboard & Android App
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Đăng ký các Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(lockers.router, prefix=settings.API_V1_STR)
app.include_router(packages.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)

@app.get("/", tags=["Health Check"])
def root():
    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs_url": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
