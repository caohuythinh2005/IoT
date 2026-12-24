// Mirrors backend/app/schemas/schemas.py and the dicts returned by the routers.

export type Role = "admin" | "shipper";

export interface LoginResponse {
  access_token: string;
  token_type: "bearer";
  role: Role;
  username: string;
}

export interface Me {
  id: number;
  username: string;
  role: Role;
}

/** Physical compartment state reported by the device (backend/app/device/protocol.py).
 *  UNKNOWN is the value the backend seeds before the first telemetry arrives. */
export type LockerStatus =
  | "UNKNOWN"
  | "EMPTY"
  | "DEPOSITING"
  | "OCCUPIED"
  | "PICKING_UP"
  | "EXPIRED"
  | "ADMIN_OPEN"
  | "FAULT";

/** GET /lockers — the "digital twin": the last observed state, not a connectivity guarantee. */
export interface LockerSlot {
  slot_id: number;
  status: LockerStatus;
  door: "OPEN" | "CLOSED";
  lock: "LOCKED" | "UNLOCKED";
  package: boolean;
  vbat: number;
  rssi: number;
  /** Device timestamp, seconds since epoch. 0 until the first telemetry. */
  last_update: number;
}

/** Shipment lifecycle (backend/app/device/authorization.py).
 *  /packages/active hides completed and cancelled, so those never reach the UI list. */
export type ShipmentState =
  | "pending" // deposit requested, waiting for the parcel to be physically placed
  | "ready" // device confirmed OCCUPIED; pickup code delivered to the recipient
  | "reserved" // a pickup request consumed the code
  | "opening" // the device is pulsing the lock / door is being opened
  | "completed"
  | "cancelled"
  | "fault"; // service reconciliation required

export interface Shipment {
  shipment_id: string;
  slot_id: number;
  state: ShipmentState;
  /** Code expiry, seconds since epoch. null while still pending. */
  expires_at: number | null;
  receiver_phone: string | null;
  receiver_email: string | null;
  /** The code has been ready for 5 minutes and the email still has not gone out. */
  delivery_overdue: boolean;
}

export interface DepositRequest {
  receiver_phone: string;
  receiver_email?: string;
  /** Compartment to use; omitted = the backend picks the first free configured one. */
  slot_id?: number;
}

/** POST /packages/deposit → 202. There is NO pickup code in this response. */
export interface DepositResponse {
  message: string;
  slot_id: number;
  shipment_id: string;
  command_id: string;
  state: "pending";
}

/** GET /packages/commands/{id}. `unknown_or_pending` means no device result yet. */
export interface CommandResult {
  id: string;
  result: "accepted" | "rejected" | "stale_or_clock_unset" | "authorization_required"
    | "device_error" | "storage_error" | "unknown_or_pending" | (string & {});
  locker?: number;
  replay?: boolean;
}

export interface ForceOpenResponse {
  message: string;
  slot_id: number;
  command_id: string;
}

export interface DeviceInfo {
  device_id: string;
  fw_ver: string | null;
  total_slots: number;
  ip: string | null;
  mac: string | null;
  /** ISO datetime, may lack a timezone suffix (naive UTC from SQLite). */
  last_heartbeat: string | null;
}

export interface SystemLog {
  id: number;
  timestamp: string;
  event_type: string;
  slot_id: number | null;
  details: string | null;
}

/** GET/PUT /cabinet (backend/app/services/cabinet.py). Sizes are inner dimensions in mm. */
export interface Compartment {
  slot_id: number;
  row: number;
  col: number;
  row_span: number;
  col_span: number;
  width_mm: number;
  height_mm: number;
  depth_mm: number;
}

export type ControlColumn = "left" | "right" | "none";

export interface CabinetLayout {
  name: string;
  variant: string;
  rows: number;
  columns: number;
  control_column: ControlColumn;
  compartments: Compartment[];
}

export interface Cabinet extends CabinetLayout {
  /** Compartments the device drives (config/cabinet.json). */
  max_compartments: number;
  updated_at: string | null;
  updated_by: string | null;
}

/** GET /admin/connection */
export interface ConnectionStatus {
  broker_host: string;
  broker_port: number;
  broker_tls: boolean;
  mqtt_connected: boolean;
  device_id: string;
  schema_version: number;
  last_heartbeat: string | null;
  heartbeat_age_s: number | null;
  device_online: boolean;
}

/** Totals for one period (`GET /admin/stats`). */
export interface StatsSummary {
  deposits: number;
  pickups: number;
  uncollected: number;
  cancelled: number;
  faults: number;
  connection_failures: number;
  avg_pickup_minutes: number | null;
}

export interface DayStats {
  /** Local calendar day, YYYY-MM-DD. */
  date: string;
  deposits: number;
  pickups: number;
  uncollected: number;
  faults: number;
  connection_failures: number;
}

export interface Stats {
  generated_at: string;
  days: number;
  today: StatsSummary;
  month: StatsSummary;
  range: StatsSummary;
  uncollected_now: number;
  daily: DayStats[];
  by_slot: { slot_id: number; deposits: number }[];
  recent_connection_events: { timestamp: string; event_type: string; details: string | null }[];
}
