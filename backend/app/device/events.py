"""Connectivity events written to system_logs, so the admin statistics can count outages."""
import logging
from app.db.models import SystemLog

logger = logging.getLogger(__name__)

DEVICE_ONLINE = "DEVICE_ONLINE"
DEVICE_OFFLINE = "DEVICE_OFFLINE"
BROKER_DISCONNECTED = "BROKER_DISCONNECTED"
BROKER_CONNECT_FAILED = "BROKER_CONNECT_FAILED"

# Events that count as a connection failure in the statistics.
CONNECTION_FAILURES = (DEVICE_OFFLINE, BROKER_DISCONNECTED, BROKER_CONNECT_FAILED)
CONNECTION_EVENTS = (DEVICE_ONLINE,) + CONNECTION_FAILURES


def record(sessions, event_type: str, details: str | None = None, slot_id: int | None = None, at=None) -> None:
    """Best effort: a logging failure must never break MQTT processing. `at` defaults to now."""
    try:
        with sessions() as db:
            db.add(SystemLog(event_type=event_type, details=details, slot_id=slot_id, timestamp=at))
            db.commit()
    except Exception:
        logger.exception("Could not record %s", event_type)
