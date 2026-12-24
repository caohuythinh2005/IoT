"""Compartment states and the deposit process, written to system_logs for the admin log page.

Pickup codes are never written.
"""
import logging
import threading
from datetime import datetime, timezone

from app.device import events

logger = logging.getLogger(__name__)

SLOT_STATE = "SLOT_STATE"
DEPOSIT_REQUESTED = "DEPOSIT_REQUESTED"
DEPOSIT_REFUSED = "DEPOSIT_REFUSED"
DEPOSIT_ACCEPTED = "DEPOSIT_ACCEPTED"
DEPOSIT_REJECTED = "DEPOSIT_REJECTED"
CODE_SENT = "CODE_SENT"
CODE_SEND_FAILED = "CODE_SEND_FAILED"
ADMIN_OPEN_ACCEPTED = "ADMIN_OPEN_ACCEPTED"
ADMIN_OPEN_REJECTED = "ADMIN_OPEN_REJECTED"

# The MQTT thread, the delivery task and API requests all copy the history.
_history_lock = threading.Lock()


def short(shipment: str) -> str:
    return shipment[:8]


def compartment(sessions, event: dict) -> None:
    """One state change reported by the device, stamped with the device's time when it has one."""
    stamp = event.get("timestamp")
    shipment = event.get("shipment_id")
    details = f"{event.get('from')} → {event.get('to')}" + (f" · #{short(shipment)}" if shipment else "")
    events.record(sessions, SLOT_STATE, details, slot_id=event.get("locker"),
                  at=datetime.fromtimestamp(stamp, timezone.utc) if type(stamp) is int and stamp else None)


def shipments(sessions, ledger) -> None:
    """Copies new shipment state changes, as SHIPMENT_<STATE> entries."""
    try:
        with _history_lock:
            for position, shipment, slot, state, at in ledger.unlogged_history():
                events.record(sessions, f"SHIPMENT_{state.upper()}", f"#{short(shipment)}", slot_id=slot,
                              at=datetime.fromtimestamp(at, timezone.utc))
                ledger.mark_logged(position)
    except Exception:
        logger.exception("Could not log shipment history")
