import { useState } from "react";
import type { Compartment, LockerSlot } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { useCommandResult, useForceOpen } from "../hooks/queries";
import { formatMm, volumeLitres } from "../lib/cabinet";
import { useT } from "../i18n";
import { commandTone, formatEpoch, isKnownCommandResult, lockerTone } from "../lib/labels";
import { Badge } from "./Badge";
import { ErrorNote } from "./ErrorNote";
import { Icon } from "./Icon";

/** Backend allocates only from snapshots up to 60 s old (DEVICE_SNAPSHOT_MAX_AGE). */
export const STALE_SECONDS = 60;

export const isStale = (slot: LockerSlot | undefined) =>
  !slot || slot.last_update === 0 || Date.now() / 1000 - slot.last_update > STALE_SECONDS;

/** Telemetry of one compartment and, for admins, the force-open action. */
export function SlotDetail({ slotId, slot, compartment, onClose }: {
  slotId: number; slot?: LockerSlot; compartment?: Compartment; onClose?: () => void;
}) {
  const { hasRole } = useAuth();
  const t = useT();
  const forceOpen = useForceOpen();
  const [asking, setAsking] = useState(false);
  const [reason, setReason] = useState("");
  const outcome = useCommandResult(forceOpen.data?.command_id).data?.result ?? "unknown_or_pending";
  const status = slot?.status ?? "UNKNOWN";

  return (
    <div className="slot-detail">
      <header>
        <strong>{t("slot.title", { id: slotId })}</strong>
        <Badge tone={lockerTone[status]}>{t(`lockerStatus.${status}`)}</Badge>
        <span className="spacer" />
        {onClose && <button className="icon-btn" onClick={onClose} aria-label={t("common.close")}><Icon name="x" size={16} /></button>}
      </header>
      <dl className="kv">
        <dt>{t("slot.door")}</dt><dd>{slot ? t(slot.door === "OPEN" ? "slot.doorOpen" : "slot.doorClosed") : "—"}</dd>
        <dt>{t("slot.lock")}</dt><dd>{slot ? t(slot.lock === "UNLOCKED" ? "slot.unlocked" : "slot.locked") : "—"}</dd>
        <dt>{t("slot.parcel")}</dt><dd>{slot ? t(slot.package ? "common.yes" : "common.no") : "—"}</dd>
        {compartment && <><dt>{t("slot.inner")}</dt><dd>{formatMm(compartment)} · {volumeLitres(compartment).toFixed(1)} L</dd></>}
        <dt>{t("slot.updated")}</dt>
        <dd>{formatEpoch(slot?.last_update)} {slot && isStale(slot) && <Badge tone="warn">{t("common.stale")}</Badge>}</dd>
      </dl>
      {status === "DEPOSITING" && slot?.door === "CLOSED" && !slot.package && (
        <p className="hint">{t("slot.waitingParcel")}</p>
      )}
      {hasRole("admin") && (asking ? (
        <form className="stack-sm" onSubmit={(e) => {
          e.preventDefault();
          forceOpen.mutate({ slotId, reason: reason.trim() || "Admin service opening" },
            { onSuccess: () => { setAsking(false); setReason(""); } });
        }}>
          <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder={t("slot.reason")}
            maxLength={300} autoFocus />
          <div className="row">
            <button className="btn danger sm" disabled={forceOpen.isPending}>{t("slot.send")}</button>
            <button type="button" className="btn ghost sm" onClick={() => setAsking(false)}>{t("common.cancel")}</button>
          </div>
        </form>
      ) : (
        <button className="btn ghost danger-text sm" onClick={() => { forceOpen.reset(); setAsking(true); }}>
          <Icon name="unlock" size={15} /> {t("slot.forceOpen")}
        </button>
      ))}
      <ErrorNote error={forceOpen.error} />
      {forceOpen.isSuccess && (
        <p className="hint">{t("slot.sent", { id: forceOpen.data.command_id.slice(0, 8) })}{" "}
          {isKnownCommandResult(outcome)
            ? <Badge tone={commandTone[outcome]}>{t(`commandResult.${outcome}`)}</Badge> : outcome}</p>
      )}
    </div>
  );
}
