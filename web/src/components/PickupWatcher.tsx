import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { ApiError } from "../api/client";
import type { Shipment } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { useWatchedShipments } from "../hooks/queries";
import { useT } from "../i18n";
import { getWatched, showNotification, subscribeWatched, unwatchShipment } from "../lib/watchlist";

/** Tells the shipper, on any page, that a parcel they deposited has been collected:
 *  the backend reports "completed" once the door was shut on an empty compartment. */
export function PickupWatcher() {
  const t = useT();
  const { user } = useAuth();
  const all = useSyncExternalStore(subscribeWatched, getWatched);
  const mine = useMemo(() => all.filter((w) => w.user === user?.username), [all, user?.username]);
  const results = useWatchedShipments(mine.map((w) => w.id));
  const [collected, setCollected] = useState<Shipment[]>([]);

  useEffect(() => {
    results.forEach((result, i) => {
      const id = mine[i]?.id;
      if (!id) return;
      const shipment = result.data;
      if (shipment?.state === "completed") {
        setCollected((list) => (list.some((s) => s.shipment_id === id) ? list : [...list, shipment]));
        showNotification(t("pickup.title", { id: shipment.slot_id }),
          t("pickup.body", { recipient: shipment.receiver_email ?? shipment.receiver_phone ?? "" }), id);
        unwatchShipment(id);
      } else if (shipment?.state === "cancelled" || shipment?.state === "fault"
        || (result.error instanceof ApiError && result.error.status === 404)) {
        unwatchShipment(id);
      }
    });
  }, [results, mine, t]);

  if (collected.length === 0) return null;
  return (
    <div className="toasts" role="status">
      {collected.map((s) => (
        <div key={s.shipment_id} className="toast">
          <div>
            <strong>{t("pickup.title", { id: s.slot_id })}</strong>
            <p>{t("pickup.body", { recipient: s.receiver_email ?? s.receiver_phone ?? "" })}</p>
          </div>
          <button className="btn ghost sm"
            onClick={() => setCollected((list) => list.filter((c) => c.shipment_id !== s.shipment_id))}>
            {t("pickup.dismiss")}
          </button>
        </div>
      ))}
    </div>
  );
}
