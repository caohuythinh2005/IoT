import json
import logging
import asyncio
from datetime import datetime, timezone, timedelta
import paho.mqtt.client as mqtt
from app.core.config import settings
from app.db.session import SessionLocal
from app.db.models import LockerSlot, PackageRecord, SecurityState, SystemLog, DeviceRegistry
from app.services.email_service import send_brute_force_alert

logger = logging.getLogger("mqtt_service")

class MQTTManager:
    def __init__(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smart_locker_backend")
        if settings.MQTT_USERNAME and settings.MQTT_PASSWORD:
            self.client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)

        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        self.loop = None

    def set_event_loop(self, loop):
        self.loop = loop

    def start(self):
        try:
            logger.info(f"Connecting to MQTT Broker at {settings.MQTT_BROKER_HOST}:{settings.MQTT_BROKER_PORT}...")
            self.client.connect(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, settings.MQTT_KEEPALIVE)
            self.client.loop_start()
        except Exception as e:
            logger.error(f"Could not connect to MQTT Broker: {e}. (Will retry automatically)")

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            logger.info("Connected to MQTT Broker successfully!")
            # Đăng ký các topic theo chuẩn đã đặc tả
            client.subscribe("smartlocker/+/metadata")
            client.subscribe("smartlocker/+/telemetry")
            client.subscribe("smartlocker/+/state")
            client.subscribe("smartlocker/+/keypad")
        else:
            logger.error(f"MQTT connection failed with code {rc}")

    def _on_disconnect(self, client, userdata, flags, rc, properties=None):
        logger.warning(f"MQTT disconnected with code: {rc}")

    def _on_message(self, client, userdata, msg):
        try:
            topic = msg.topic
            payload_str = msg.payload.decode("utf-8")
            payload = json.loads(payload_str)
            logger.info(f"[MQTT RECV] {topic} -> {payload}")

            parts = topic.split("/")
            if len(parts) < 3:
                return

            device_id = parts[1]
            sub_topic = parts[2]

            db = SessionLocal()
            try:
                if sub_topic == "metadata":
                    self._handle_metadata(db, device_id, payload)
                elif sub_topic == "telemetry":
                    self._handle_telemetry(db, device_id, payload)
                elif sub_topic == "state":
                    self._handle_state(db, device_id, payload)
                elif sub_topic == "keypad":
                    self._handle_keypad(db, device_id, payload)
            finally:
                db.close()

        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    def publish_command(self, device_id: str, command_dict: dict):
        topic = f"smartlocker/{device_id}/command"
        payload_str = json.dumps(command_dict)
        self.client.publish(topic, payload_str)
        logger.info(f"[MQTT PUB] {topic} -> {payload_str}")

    def _handle_metadata(self, db, device_id: str, payload: dict):
        dev = db.query(DeviceRegistry).filter(DeviceRegistry.device_id == device_id).first()
        if not dev:
            dev = DeviceRegistry(device_id=device_id)
            db.add(dev)
        dev.fw_ver = payload.get("fw_ver", dev.fw_ver)
        dev.total_slots = payload.get("total_slots", dev.total_slots)
        dev.ip = payload.get("ip", dev.ip)
        dev.mac = payload.get("mac", dev.mac)
        dev.last_heartbeat = datetime.now(timezone.utc)
        db.commit()

    def _handle_telemetry(self, db, device_id: str, payload: dict):
        slot_id = payload.get("slot_id")
        door = payload.get("door")          # "CLOSED" / "OPEN"
        package = payload.get("package")    # True / False
        vbat = payload.get("vbat", 12.0)
        rssi = payload.get("rssi", -60)
        timestamp = payload.get("timestamp", int(datetime.now(timezone.utc).timestamp()))

        slot = db.query(LockerSlot).filter(LockerSlot.slot_id == slot_id).first()
        if not slot:
            return

        old_door = slot.door
        old_package = slot.package

        slot.door = door
        slot.package = package
        slot.vbat = vbat
        slot.rssi = rssi
        slot.last_update = timestamp

        # Logic State Machine cập nhật trạng thái ngăn tủ
        if door == "OPEN":
            slot.lock = "UNLOCKED"
            slot.status = "OPEN"
        elif door == "CLOSED":
            slot.lock = "LOCKED"
            if package:
                # Có hàng trong tủ
                if slot.status != "EXPIRED":
                    slot.status = "OCCUPIED"
            else:
                # Cửa đóng và không có hàng -> EMPTY
                # Kiểm tra nếu vừa hoàn tất việc lấy đồ
                active_pkg = db.query(PackageRecord).filter(
                    PackageRecord.slot_id == slot_id,
                    PackageRecord.otp_used == False
                ).first()
                if active_pkg and old_package is True:
                    active_pkg.otp_used = True
                    log = SystemLog(
                        event_type="PICKUP_COMPLETED",
                        slot_id=slot_id,
                        details=f"Customer picked up package successfully. Slot #{slot_id} is now EMPTY."
                    )
                    db.add(log)
                slot.status = "EMPTY"

        db.commit()

    def _handle_state(self, db, device_id: str, payload: dict):
        slot_id = payload.get("slot_id")
        status = payload.get("status")
        lock = payload.get("lock")
        last_update = payload.get("last_update", int(datetime.now(timezone.utc).timestamp()))

        slot = db.query(LockerSlot).filter(LockerSlot.slot_id == slot_id).first()
        if slot:
            if status:
                slot.status = status
            if lock:
                slot.lock = lock
            slot.last_update = last_update
            db.commit()

    def _handle_keypad(self, db, device_id: str, payload: dict):
        otp_input = str(payload.get("otp", "")).strip()
        sec = db.query(SecurityState).filter(SecurityState.id == 1).first()
        now = datetime.now(timezone.utc)

        # 1. Kiểm tra lockout
        if sec and sec.lockout_until and sec.lockout_until.replace(tzinfo=timezone.utc) > now:
            remaining = int((sec.lockout_until.replace(tzinfo=timezone.utc) - now).total_seconds())
            logger.warning(f"Keypad is LOCKED. Remaining: {remaining}s")
            return

        # 2. Tìm mã OTP trong PackageRecord
        package = db.query(PackageRecord).filter(
            PackageRecord.otp == otp_input,
            PackageRecord.otp_used == False,
            PackageRecord.expires_at > now
        ).first()

        if package:
            # OTP ĐÚNG
            logger.info(f"OTP Verified successfully for Slot #{package.slot_id}")
            if sec:
                sec.failed_attempts = 0
                sec.lockout_until = None

            # Ra lệnh mở chốt điện
            cmd = {
                "cmd": "UNLOCK_SLOT",
                "slot_id": package.slot_id,
                "duration_ms": settings.DEFAULT_UNLOCK_DURATION_MS,
                "req_id": f"CMD_OTP_{int(now.timestamp())}",
                "issued_by": "USER_OTP"
            }
            self.publish_command(device_id, cmd)

            # Cập nhật slot state
            slot = db.query(LockerSlot).filter(LockerSlot.slot_id == package.slot_id).first()
            if slot:
                slot.lock = "UNLOCKED"
                slot.status = "OPEN"

            log = SystemLog(
                event_type="CORRECT_OTP",
                slot_id=package.slot_id,
                details=f"Valid OTP entered. Unlocking slot #{package.slot_id}."
            )
            db.add(log)
            db.commit()

        else:
            # OTP SAI
            if sec:
                sec.failed_attempts += 1
                logger.warning(f"Invalid OTP entered. Failed attempts: {sec.failed_attempts}/{settings.MAX_FAILED_ATTEMPTS}")

                if sec.failed_attempts >= settings.MAX_FAILED_ATTEMPTS:
                    # KÍCH HOẠT CHẾ ĐỘ BRUTE-FORCE LOCKOUT
                    sec.lockout_until = now + timedelta(seconds=settings.LOCKOUT_SECONDS)

                    # 1. Bật còi báo động 5s
                    alarm_cmd = {
                        "cmd": "TRIGGER_ALARM",
                        "duration_ms": settings.ALARM_DURATION_MS,
                        "req_id": f"CMD_ALARM_{int(now.timestamp())}",
                        "issued_by": "BRUTE_FORCE_ALERT"
                    }
                    self.publish_command(device_id, alarm_cmd)

                    # 2. Gửi email cảnh báo khẩn cấp cho Admin qua Gmail SMTP
                    if self.loop:
                        asyncio.run_coroutine_threadsafe(
                            send_brute_force_alert(sec.failed_attempts),
                            self.loop
                        )

                    log = SystemLog(
                        event_type="BRUTE_FORCE_LOCKOUT",
                        slot_id=None,
                        details=f"Brute-force detected (>={sec.failed_attempts} attempts). Locked for {settings.LOCKOUT_SECONDS}s."
                    )
                    db.add(log)

                else:
                    log = SystemLog(
                        event_type="INVALID_OTP",
                        slot_id=None,
                        details=f"Invalid OTP attempt {sec.failed_attempts}/{settings.MAX_FAILED_ATTEMPTS}."
                    )
                    db.add(log)

                db.commit()

mqtt_manager = MQTTManager()
