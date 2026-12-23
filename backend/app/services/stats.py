"""Admin statistics: deposits, pickups, uncollected parcels and connection failures per day.

Shipment counts come from the device ledger's state history (a parcel counts as deposited when
its shipment becomes `ready`, as collected when it becomes `completed`); connection failures come
from `system_logs`. Days are calendar days in the caller's time zone.
"""
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.models import SystemLog
from app.device import events


class DayStats(BaseModel):
    date: date
    deposits: int = 0
    pickups: int = 0
    uncollected: int = 0
    faults: int = 0
    connection_failures: int = 0


class SlotStats(BaseModel):
    slot_id: int
    deposits: int


class ConnectionEvent(BaseModel):
    timestamp: datetime
    event_type: str
    details: str | None


class Summary(BaseModel):
    deposits: int
    pickups: int
    uncollected: int
    cancelled: int
    faults: int
    connection_failures: int
    avg_pickup_minutes: float | None


class StatsResponse(BaseModel):
    generated_at: datetime
    days: int
    today: Summary
    month: Summary
    range: Summary
    uncollected_now: int
    daily: list[DayStats]
    by_slot: list[SlotStats]
    recent_connection_events: list[ConnectionEvent]


def _as_utc(stamp: datetime) -> datetime:
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def build(db: Session, ledger, days: int, tz_minutes: int, now: int | None = None) -> StatsResponse:
    """Statistics for the last `days` local days; `tz_minutes` is the caller's UTC offset."""
    now = int(time.time()) if now is None else now
    zone = timezone(timedelta(minutes=tz_minutes))
    local_now = datetime.fromtimestamp(now, zone)
    today = local_now.date()
    first_day = today - timedelta(days=days - 1)
    month_start = today.replace(day=1)
    start = min(first_day, month_start)
    since = int(datetime.combine(start, datetime.min.time(), zone).timestamp())

    day_of = lambda epoch: datetime.fromtimestamp(epoch, zone).date()
    counters = {"ready": Counter(), "completed": Counter(), "cancelled": Counter(), "fault": Counter()}
    ready_at, waits, slots = {}, [], Counter()
    for shipment, slot, state, at in ledger.history(since):
        day = day_of(at)
        if state in counters:
            counters[state][day] += 1
        if state == "ready":
            ready_at[shipment] = at
            if day >= first_day:
                slots[slot] += 1
        elif state == "completed" and shipment in ready_at:
            waits.append((day, (at - ready_at[shipment]) / 60))

    uncollected = Counter(day_of(expires) for _, _, expires in ledger.uncollected(now))
    failures = Counter()
    recent = []
    rows = (db.query(SystemLog)
            .filter(SystemLog.event_type.in_(events.CONNECTION_EVENTS),
                    SystemLog.timestamp >= datetime.fromtimestamp(since, timezone.utc))
            .order_by(SystemLog.id.desc()).all())
    for row in rows:
        stamp = _as_utc(row.timestamp)
        if row.event_type in events.CONNECTION_FAILURES:
            failures[stamp.astimezone(zone).date()] += 1
        if len(recent) < 10:
            recent.append(ConnectionEvent(timestamp=stamp, event_type=row.event_type, details=row.details))

    def summary(lo: date, hi: date) -> Summary:
        pick = lambda counter: sum(n for day, n in counter.items() if lo <= day <= hi)
        minutes = [m for day, m in waits if lo <= day <= hi]
        return Summary(deposits=pick(counters["ready"]), pickups=pick(counters["completed"]),
                       uncollected=pick(uncollected), cancelled=pick(counters["cancelled"]),
                       faults=pick(counters["fault"]), connection_failures=pick(failures),
                       avg_pickup_minutes=round(sum(minutes) / len(minutes), 1) if minutes else None)

    daily = []
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        daily.append(DayStats(date=day, deposits=counters["ready"][day], pickups=counters["completed"][day],
                              uncollected=uncollected[day], faults=counters["fault"][day],
                              connection_failures=failures[day]))
    return StatsResponse(
        generated_at=datetime.fromtimestamp(now, timezone.utc), days=days,
        today=summary(today, today), month=summary(month_start, today), range=summary(first_day, today),
        uncollected_now=sum(uncollected.values()), daily=daily,
        by_slot=[SlotStats(slot_id=slot, deposits=n) for slot, n in sorted(slots.items())],
        recent_connection_events=recent)
