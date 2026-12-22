import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminApi, lockersApi, packagesApi } from "../api/endpoints";
import type { DepositRequest } from "../api/types";

/** Telemetry and shipment state change by themselves (device → MQTT → backend),
 *  and the backend has no push channel, so the UI polls. */
const POLL_MS = 3000;

export const keys = {
  lockers: ["lockers"] as const,
  shipments: ["shipments", "active"] as const,
  command: (id: string) => ["command", id] as const,
  device: ["admin", "device"] as const,
  logs: ["admin", "logs"] as const,
};

export const useLockers = () =>
  useQuery({ queryKey: keys.lockers, queryFn: lockersApi.list, refetchInterval: POLL_MS });

export const useActiveShipments = () =>
  useQuery({ queryKey: keys.shipments, queryFn: packagesApi.active, refetchInterval: POLL_MS });

/** Polls until the device has reported a result for the command, then stops. */
export const useCommandResult = (commandId: string | undefined) =>
  useQuery({
    queryKey: keys.command(commandId ?? ""),
    queryFn: () => packagesApi.commandResult(commandId!),
    enabled: !!commandId,
    refetchInterval: (q) => (q.state.data && q.state.data.result !== "unknown_or_pending" ? false : POLL_MS),
  });

export const useDevice = () =>
  useQuery({ queryKey: keys.device, queryFn: adminApi.device, refetchInterval: 10_000 });

export const useLogs = (limit: number) =>
  useQuery({ queryKey: [...keys.logs, limit], queryFn: () => adminApi.logs(limit), refetchInterval: 10_000 });

export function useDeposit() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: DepositRequest) => packagesApi.deposit(body),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: keys.shipments }); },
  });
}

export function useForceOpen() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ slotId, reason }: { slotId: number; reason: string }) => lockersApi.forceOpen(slotId, reason),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: keys.lockers });
      void qc.invalidateQueries({ queryKey: keys.logs });
    },
  });
}
