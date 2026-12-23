import { request } from "./client";
import type {
  Cabinet, CabinetLayout, CommandResult, ConnectionStatus, DepositRequest, DepositResponse,
  DeviceInfo, ForceOpenResponse, LockerSlot, LoginResponse, Me, Shipment, Stats, SystemLog,
} from "./types";

export const authApi = {
  login: (username: string, password: string) =>
    request<LoginResponse>("/auth/login", { method: "POST", auth: false, body: JSON.stringify({ username, password }) }),
  me: () => request<Me>("/auth/me"),
};

export const lockersApi = {
  list: () => request<LockerSlot[]>("/lockers"),
  get: (slotId: number) => request<LockerSlot>(`/lockers/${slotId}`),
  forceOpen: (slotId: number, reason: string) =>
    request<ForceOpenResponse>(`/lockers/${slotId}/force-open`, { method: "POST", body: JSON.stringify({ reason }) }),
};

export const packagesApi = {
  deposit: (body: DepositRequest) =>
    request<DepositResponse>("/packages/deposit", { method: "POST", body: JSON.stringify(body) }),
  active: () => request<Shipment[]>("/packages/active"),
  get: (shipmentId: string) => request<Shipment>(`/packages/${encodeURIComponent(shipmentId)}`),
  commandResult: (commandId: string) => request<CommandResult>(`/packages/commands/${encodeURIComponent(commandId)}`),
};

export const cabinetApi = {
  get: () => request<Cabinet>("/cabinet"),
  save: (layout: CabinetLayout) => request<Cabinet>("/cabinet", { method: "PUT", body: JSON.stringify(layout) }),
};

export const adminApi = {
  device: () => request<DeviceInfo | null>("/admin/device"),
  connection: () => request<ConnectionStatus>("/admin/connection"),
  logs: (limit = 100) => request<SystemLog[]>(`/admin/logs?limit=${limit}`),
  /** Days are counted in the browser's time zone. */
  stats: (days: number) =>
    request<Stats>(`/admin/stats?days=${days}&tz_minutes=${-new Date().getTimezoneOffset()}`),
};
