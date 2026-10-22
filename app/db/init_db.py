from app.db.session import engine, Base, SessionLocal
from app.db.models import LockerSlot, User, SecurityState, DeviceRegistry
from app.core.security import hash_password
from app.core.config import settings

def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Initialize 4 locker slots if not present
        existing_slots = db.query(LockerSlot).count()
        if existing_slots == 0:
            for i in range(1, settings.TOTAL_SLOTS + 1):
                slot = LockerSlot(
                    slot_id=i,
                    status="EMPTY",
                    door="CLOSED",
                    lock="LOCKED",
                    package=False,
                    vbat=12.4,
                    rssi=-65
                )
                db.add(slot)
            db.commit()
            print("Initialized 4 locker slots.")

        # Initialize Default Users
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            admin_user = User(
                username="admin",
                hashed_password=hash_password("admin123"),
                role="admin"
            )
            db.add(admin_user)
            print("Created default admin user: admin / admin123")

        shipper_user = db.query(User).filter(User.username == "shipper").first()
        if not shipper_user:
            shipper_user = User(
                username="shipper",
                hashed_password=hash_password("shipper123"),
                role="shipper"
            )
            db.add(shipper_user)
            print("Created default shipper user: shipper / shipper123")

        # Initialize Security State
        sec = db.query(SecurityState).filter(SecurityState.id == 1).first()
        if not sec:
            sec = SecurityState(id=1, failed_attempts=0, lockout_until=None)
            db.add(sec)

        # Initialize Default Device Registry
        dev = db.query(DeviceRegistry).filter(DeviceRegistry.device_id == settings.DEFAULT_DEVICE_ID).first()
        if not dev:
            dev = DeviceRegistry(
                device_id=settings.DEFAULT_DEVICE_ID,
                fw_ver="1.0.4",
                total_slots=settings.TOTAL_SLOTS,
                ip="192.168.1.50",
                mac="24:6F:28:1A:BC:01"
            )
            db.add(dev)

        db.commit()
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
