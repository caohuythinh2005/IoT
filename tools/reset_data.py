#!/usr/bin/env python3
"""Delete all backend data except the accounts (the `users` table).

Run with the backend virtual environment, from anywhere:

    backend/.venv/bin/python tools/reset_data.py            # asks for confirmation
    backend/.venv/bin/python tools/reset_data.py --yes      # no prompt
    backend/.venv/bin/python tools/reset_data.py --dry-run  # only show what would be deleted

What it does
  * smart_locker.db (DATABASE_URL): empties every table except `users`, then re-creates the
    baseline rows the app expects (locker slots in the UNKNOWN state, security state, the default
    device registry entry), exactly like a first start would. Accounts are never modified.
  * data/device.sqlite3 (DEVICE_DB): empties every table (shipments, pickup-code digests,
    deliveries, device events, access limits, snapshots). It holds no accounts.
  * data/device.key (the HMAC key) is left alone.

A timestamped backup of both databases is written to backend/data/backups/ first (the folder is
git-ignored); pass --no-backup to skip it. It is safe to run while the backend is up (SQLite
locks the files), but the backend keeps some state in memory, so restart it afterwards for a
completely clean state.
"""
import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
KEEP_TABLES = {"users"}  # account data


def sqlite_path(url: str) -> Path:
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        sys.exit(f"Only SQLite databases are supported (DATABASE_URL={url!r}).")
    return Path(url[len(prefix):])


def tables(conn: sqlite3.Connection):
    return [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]


def counts(path: Path):
    if not path.exists():
        return {}
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables(conn)}
    finally:
        conn.close()


def backup(path: Path, folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / path.name
    source, dest = sqlite3.connect(path), sqlite3.connect(target)
    try:
        source.backup(dest)
    finally:
        dest.close()
        source.close()
    return target


def wipe(path: Path, keep):
    conn = sqlite3.connect(path, timeout=30)
    try:
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute("BEGIN IMMEDIATE")
        names = tables(conn)
        has_sequence = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone() is not None
        for name in names:
            if name in keep:
                continue
            conn.execute(f'DELETE FROM "{name}"')
            if has_sequence:
                conn.execute("DELETE FROM sqlite_sequence WHERE name=?", (name,))
        conn.commit()
        conn.execute("VACUUM")  # drop the deleted rows from the file itself
    finally:
        conn.close()


def reseed_app_db(settings):
    """Re-create the non-account baseline rows (same defaults as app.db.init_db, without users)."""
    from app.db.models import DeviceRegistry, LockerSlot, SecurityState
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        for slot_id in range(1, settings.TOTAL_SLOTS + 1):
            db.add(LockerSlot(slot_id=slot_id, status="UNKNOWN", door="CLOSED", lock="LOCKED",
                              package=False, vbat=0, rssi=0))
        db.add(SecurityState(id=1, failed_attempts=0, lockout_until=None))
        db.add(DeviceRegistry(device_id=settings.DEFAULT_DEVICE_ID, fw_ver=None,
                              total_slots=settings.TOTAL_SLOTS, ip=None, mac=None))
        db.commit()
    finally:
        db.close()


def show(title, rows, keep=None):
    print(f"\n{title}")
    for name, n in rows.items():
        note = "" if keep is None else ("  KEEP" if name in keep else "  delete")
        print(f"  {name:<18} {n:>6} rows{note}")


def main():
    parser = argparse.ArgumentParser(description="Delete all data except account data.")
    parser.add_argument("--yes", "-y", action="store_true", help="do not ask for confirmation")
    parser.add_argument("--dry-run", action="store_true", help="only show what would be deleted")
    parser.add_argument("--no-backup", action="store_true", help="do not back the databases up first")
    args = parser.parse_args()

    import os
    os.chdir(BACKEND)  # DATABASE_URL / DEVICE_DB are relative to the backend folder
    sys.path.insert(0, str(BACKEND))
    from app.core.config import settings

    app_db, device_db = sqlite_path(settings.DATABASE_URL), Path(settings.DEVICE_DB)
    targets = [(app_db, KEEP_TABLES, "App database"), (device_db, set(), "Device database")]
    targets = [(p, k, label) for p, k, label in targets if p.exists()]
    if not targets:
        sys.exit("No database files found; nothing to do.")

    for path, keep, label in targets:
        show(f"{label}: {path.resolve()}", counts(path), keep)
    if args.dry_run:
        print("\nDry run: nothing was changed.")
        return
    if not args.yes:
        answer = input("\nDelete everything marked 'delete' above? This cannot be undone. [y/N] ")
        if answer.strip().lower() not in ("y", "yes"):
            sys.exit("Aborted; nothing was changed.")

    if not args.no_backup:
        folder = BACKEND / "data" / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S")
        for path, _, _ in targets:
            print(f"Backup: {backup(path, folder)}")

    for path, keep, _ in targets:
        wipe(path, keep)
        if path == app_db:
            reseed_app_db(settings)

    for path, _, label in targets:
        show(f"{label} after reset", counts(path))
    conn = sqlite3.connect(f"file:{app_db}?mode=ro", uri=True)
    try:
        names = [r[0] for r in conn.execute("SELECT username FROM users ORDER BY id")]
    finally:
        conn.close()
    print(f"\nAccounts kept: {', '.join(names) or '(none)'}")


if __name__ == "__main__":
    main()
