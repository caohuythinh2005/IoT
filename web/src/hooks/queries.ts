import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminApi, cabinetApi, lockersApi, packagesApi } from "../api/endpoints";
import type { CabinetLayout, DepositRequest } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { watchShipment } from "../lib/watchlist";

/** Telemetry and shipment state change by themselves (device → MQTT → backend),
 *  and the backend has no push channel, so the UI polls. */
const POLL_MS = 3000;

export const keys = {
  lockers: ["lockers"] as const,
  shipments: ["shipments", "active"] as const,
  command: (id: string) => ["command", id] as const,
  device: ["admin", "device"] as const,
  connection: ["admin", "connection"] as const,
  logs: ["admin", "logs"] as const,
  stats: ["admin", "stats"] as const,
  cabinet: ["cabinet"] as const,
};

export const useLockers = () =>
  useQuery({ queryKey: keys.lockers, queryFn: lockersApi.list, refetchInterval: POLL_MS });

export const useActiveShipments = () =>
  useQuery({ queryKey: keys.shipments, queryFn: packagesApi.active, refetchInterval: POLL_MS });

/** Follows one shipment until it can no longer change. */
export const useShipment = (shipmentId: string) =>
  useQuery({
    queryKey: ["shipments", shipmentId],
    queryFn: () => packagesApi.get(shipmentId),
    refetchInterval: (q) => (["completed", "cancelled", "fault"].includes(q.state.data?.state ?? "") ? false : POLL_MS),
  });

/** Follows shipments waiting to be collected, also while the tab is hidden. */
export const useWatchedShipments = (ids: string[]) =>
  useQueries({
    queries: ids.map((id) => ({
      queryKey: ["shipments", id],
      queryFn: () => packagesApi.get(id),
      refetchInterval: POLL_MS,
      refetchIntervalInBackground: true,
    })),
  });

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

export const useConnection = (enabled = true) =>
  useQuery({ queryKey: keys.connection, queryFn: adminApi.connection, refetchInterval: 5_000, enabled });

/** The layout changes only when an admin saves it. */
export const useCabinet = () =>
  useQuery({ queryKey: keys.cabinet, queryFn: cabinetApi.get, staleTime: 60_000 });

export function useSaveCabinet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (layout: CabinetLayout) => cabinetApi.save(layout),
    onSuccess: (saved) => {
      qc.setQueryData(keys.cabinet, saved);
      void qc.invalidateQueries({ queryKey: keys.logs });
    },
  });
}

export const useStats = (days: number) =>
  useQuery({ queryKey: [...keys.stats, days], queryFn: () => adminApi.stats(days), refetchInterval: 30_000 });

export const useLogs = (limit: number) =>
  useQuery({ queryKey: [...keys.logs, limit], queryFn: () => adminApi.logs(limit), refetchInterval: 10_000 });

export function useDeposit() {
  const qc = useQueryClient();
  const { user } = useAuth();
  return useMutation({
    mutationFn: (body: DepositRequest) => packagesApi.deposit(body),
    onSuccess: (deposit) => {
      if (user) watchShipment(deposit.shipment_id, user.username);
      void qc.invalidateQueries({ queryKey: keys.shipments });
    },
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
