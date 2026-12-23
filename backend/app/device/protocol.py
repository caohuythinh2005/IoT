"""Validate the device identity, topic and schema before business processing."""
import json
import re

from app.core.config import settings

STATES = {"EMPTY", "DEPOSITING", "OCCUPIED", "PICKING_UP", "EXPIRED", "ADMIN_OPEN", "FAULT"}
TYPES = {"state": "telemetry", "events": "event", "ack": "command_result", "auth_request": "access_request"}


def decode(topic, payload, device, retained=False):
    parts = topic.split("/")
    if len(parts) != 3 or parts[:2] != ["locker", device] or len(payload) > 8192:
        raise ValueError("Invalid topic or payload size")
    kind = parts[2]
    value = json.loads(payload)
    if kind == "online":
        if type(value) is not bool:
            raise ValueError("Invalid online status")
        return kind, value
    if kind not in TYPES or not isinstance(value, dict):
        raise ValueError("Unsupported message")
    if value.get("schema_version") != 4 or value.get("device_id") != device or value.get("type") != TYPES[kind]:
        raise ValueError("Invalid schema or identity")
    if retained and kind != "state":
        raise ValueError("Retained operation rejected")
    if kind == "state":
        slots = value.get("lockers")
        if not isinstance(slots, list) or len(slots) != settings.TOTAL_SLOTS or not all(isinstance(s, dict) for s in slots):
            raise ValueError("Invalid snapshot")
        if any(type(s.get("id")) is not int for s in slots) or {s["id"] for s in slots} != set(range(1, settings.TOTAL_SLOTS + 1)):
            raise ValueError("Invalid slots")
        for slot in slots:
            if slot.get("state") not in STATES or any(type(slot.get(k)) is not bool for k in ("door_closed","parcel_present","lock_command_active")):
                raise ValueError("Invalid slot state")
    if kind == "events":
        identifier = value.get("event_id", "")
        if not isinstance(identifier, str) or not re.fullmatch(re.escape(device)+r":[1-9][0-9]{0,19}", identifier) or int(identifier.split(":")[-1]) >= 2**64:
            raise ValueError("Invalid event ID")
        if value.get("event") == "state_changed" and (value.get("to") not in STATES or type(value.get("locker")) is not int or not 1 <= value["locker"] <= settings.TOTAL_SLOTS):
            raise ValueError("Invalid state event")
    if kind == "ack" and (not isinstance(value.get("id"), str) or not 1 <= len(value["id"]) <= 32):
        raise ValueError("Invalid command result")
    return kind, value
