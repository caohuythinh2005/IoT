import type { LockerStatus, ShipmentState } from "../api/types";
import { intlLocale } from "../i18n";

/** Visual tone of a status; the text comes from the i18n dictionaries
 *  (`lockerStatus.*`, `shipmentState.*`, `commandResult.*`). */
export type Tone = "neutral" | "ok" | "info" | "warn" | "bad";

export const lockerTone: Record<LockerStatus, Tone> = {
  UNKNOWN: "neutral", EMPTY: "ok", DEPOSITING: "info", OCCUPIED: "info",
  PICKING_UP: "warn", EXPIRED: "bad", ADMIN_OPEN: "warn", FAULT: "bad",
};

export const shipmentTone: Record<ShipmentState, Tone> = {
  pending: "info", ready: "ok", reserved: "warn", opening: "warn",
  completed: "neutral", cancelled: "neutral", fault: "bad",
};

/** Device-reported command outcomes; `unknown_or_pending` means no result yet. */
export const COMMAND_RESULTS = ["unknown_or_pending", "accepted", "rejected", "stale_or_clock_unset",
  "authorization_required", "device_error", "storage_error"] as const;
export type KnownCommandResult = (typeof COMMAND_RESULTS)[number];

export const commandTone: Record<KnownCommandResult, Tone> = {
  unknown_or_pending: "info", accepted: "ok", rejected: "bad", stale_or_clock_unset: "bad",
  authorization_required: "bad", device_error: "bad", storage_error: "bad",
};

export const isKnownCommandResult = (r: string): r is KnownCommandResult =>
  (COMMAND_RESULTS as readonly string[]).includes(r);

/** Device timestamps are epoch seconds; 0/null means "never". */
export function formatEpoch(seconds: number | null | undefined): string {
  return seconds ? new Date(seconds * 1000).toLocaleString(intlLocale()) : "—";
}

/** SQLite returns naive UTC datetimes ("2026-11-10T12:00:00"); force UTC parsing. */
export function parseUtcIso(iso: string): Date {
  const hasZone = /[zZ]|[+-]\d\d:?\d\d$/.test(iso);
  return new Date(hasZone ? iso : `${iso}Z`);
}

export function formatUtcIso(iso: string | null | undefined): string {
  return iso ? parseUtcIso(iso).toLocaleString(intlLocale()) : "—";
}
