"""MQTT transport for firmware schema v4. Never log credentials."""
import asyncio
import base64
import json
import logging
import queue
import secrets
import threading
import time
from pathlib import Path
import paho.mqtt.client as mqtt
from app.core.config import settings
from app.db.session import SessionLocal
from app.device import audit, events
from app.device.authorization import Authorization, AuthConfig
from app.device.handlers import DeviceGateway
from app.services.email_service import send_admin_alert, send_otp_email

logger = logging.getLogger(__name__)


def client_id():
    """A fixed id lets a broker keep only one backend; backends that share the work need distinct ids."""
    name = "backend-"+settings.DEFAULT_DEVICE_ID
    return f"{name}-{secrets.token_hex(4)}" if settings.MQTT_SHARED_GROUP else name


def subscriptions():
    """Every backend follows the device's state; with a shared group, each other message goes to one of them."""
    group = f"$share/{settings.MQTT_SHARED_GROUP}/" if settings.MQTT_SHARED_GROUP else ""
    prefix = f"locker/{settings.DEFAULT_DEVICE_ID}/"
    return [prefix+suffix for suffix in ("state", "online")] + \
           [group+prefix+suffix for suffix in ("events", "ack", "auth_request")]


def device_key():
    """The key of the pickup codes: DEVICE_KEY, or a file that is created on first start."""
    if settings.DEVICE_KEY:
        return base64.b64decode(settings.DEVICE_KEY)
    path = Path(settings.DEVICE_KEY_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(secrets.token_bytes(32))
    except FileExistsError:
        pass
    return path.read_bytes()


class MQTTManager:
    def __init__(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id())
        if settings.MQTT_USERNAME:
            self.client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)
        if settings.MQTT_TLS:
            self.client.tls_set(ca_certs=settings.MQTT_CA_FILE)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_connect_fail = self._on_connect_fail
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(1, 30)
        self.loop, self.gateway, self.delivery_task = None, None, None
        # Log one failure per outage, not one per reconnect attempt.
        self.link_failed, self.stopping = False, False
        self._initialize_lock = threading.Lock()
        # Paho sends and receives on one thread. A slow database must not hold up outgoing commands,
        # which the device refuses after a few seconds, so messages are processed on another thread.
        self._inbox, self._worker = queue.SimpleQueue(), None

    def initialize(self):
        with self._initialize_lock:
            if self.gateway is None:
                if not settings.uses_postgres:
                    Path(settings.DEVICE_DB).parent.mkdir(parents=True, exist_ok=True)
                auth = Authorization(settings.ledger_target, device_key(), settings.DEFAULT_DEVICE_ID,
                    AuthConfig(code_ttl=settings.OTP_EXPIRE_HOURS*3600,
                        max_attempts=settings.MAX_FAILED_ATTEMPTS, block_seconds=settings.LOCKOUT_SECONDS),
                    max_age=settings.DEVICE_SNAPSHOT_MAX_AGE)
                self.gateway = DeviceGateway(auth, SessionLocal, self.publish, settings.DEVICE_DEMO_DEPOSIT)
        return self.gateway

    def set_event_loop(self, loop):
        self.loop = loop

    def start(self):
        self.initialize()
        self._worker = threading.Thread(target=self._process_messages, name="device-messages", daemon=True)
        self._worker.start()
        self.client.connect_async(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, settings.MQTT_KEEPALIVE)
        self.client.loop_start()
        self.delivery_task = asyncio.create_task(self.deliver_notifications())

    def stop(self):
        self.stopping = True
        if self.delivery_task:
            self.delivery_task.cancel()
        self.client.disconnect()
        self.client.loop_stop()
        if self._worker:
            self._inbox.put(None)
            self._worker.join(10)

    def _on_connect(self, client, userdata, flags, reason, properties=None):
        if reason == 0:
            for topic in subscriptions():
                client.subscribe(topic, qos=1)
            logger.info("MQTT connected; subscribed to firmware schema v4")
            self.link_failed = False
        else:
            self._link_failure(events.BROKER_CONNECT_FAILED, str(reason))

    def _on_connect_fail(self, client, userdata):
        self._link_failure(events.BROKER_CONNECT_FAILED, f"{settings.MQTT_BROKER_HOST}:{settings.MQTT_BROKER_PORT}")

    def _link_failure(self, event_type, details):
        if not self.link_failed and not self.stopping:
            self.link_failed = True
            events.record(SessionLocal, event_type, details)

    def _on_disconnect(self, client, userdata, flags, reason, properties=None):
        if self.gateway:
            self.gateway.auth.live_at = 0
        logger.info("MQTT disconnected")
        self._link_failure(events.BROKER_DISCONNECTED, str(reason))

    def _on_message(self, client, userdata, message):
        self._inbox.put((message.topic, message.payload, message.retain, int(time.time())))

    def _process_messages(self):
        """Handles messages in order, using their arrival time as the current time."""
        while (item := self._inbox.get()) is not None:
            topic, payload, retained, arrived = item
            try:
                self.initialize().receive(topic, payload, retained, arrived)
            except Exception:
                logger.exception("Device message rejected or processing failed; no event ACK sent")

    def publish(self, topic, payload):
        if not self.client.is_connected():
            raise RuntimeError("MQTT broker is unavailable")
        result = self.client.publish(topic, json.dumps(payload, separators=(",", ":")), qos=1, retain=False)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError("MQTT publish failed")

    def publish_command(self, device_id, command):
        if device_id != settings.DEFAULT_DEVICE_ID:
            raise ValueError("Device is not configured")
        self.publish(f"locker/{device_id}/command", command)

    async def deliver_notifications(self):
        retry, alerts = {}, []  # shipment -> (failures, next attempt); unsent admin alerts
        clock = asyncio.get_running_loop().time
        alerts_at = 0
        while True:
            try:
                for item in self.gateway.auth.take_notifications():
                    if not item["email"] and not settings.DEVICE_DEMO_DEPOSIT:
                        continue
                    shipment = item["shipment_id"]
                    failures, next_at = retry.get(shipment, (0, 0))
                    if clock() < next_at:
                        continue
                    try:
                        await send_otp_email(item["email"] or "local-demo", item["code"], item["slot_id"], str(item["expires_at"]))
                    except Exception:
                        logger.error("Recipient delivery failed; will retry")
                        if not failures:
                            events.record(SessionLocal, audit.CODE_SEND_FAILED, f"#{audit.short(shipment)}",
                                          slot_id=item["slot_id"])
                        retry[shipment] = (failures+1, clock()+min(2 << min(failures, 6), 120))
                        continue
                    retry.pop(shipment, None)
                    self.gateway.auth.delivered(shipment)
                    events.record(SessionLocal, audit.CODE_SENT,
                                  f"#{audit.short(shipment)} → {item['email'] or 'local-demo'}",
                                  slot_id=item["slot_id"])
                alerts += self.gateway.auth.take_alerts()
                if alerts and clock() >= alerts_at:
                    alerts_at = clock()+30  # spaces out retries; a sent alert resets it
                    await send_admin_alert(*alerts[0])
                    alerts.pop(0)
                    alerts_at = 0
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.error("Email delivery failed; will retry")
            await asyncio.sleep(2)


mqtt_manager = MQTTManager()
