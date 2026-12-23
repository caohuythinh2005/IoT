import { Link } from "react-router-dom";
import { Badge } from "../components/Badge";
import { useCabinetFocus } from "../components/CabinetContext";
import { ErrorNote } from "../components/ErrorNote";
import { Icon } from "../components/Icon";
import { PageHeader } from "../components/PageHeader";
import { isStale } from "../components/SlotDetail";
import { useActiveShipments, useCabinet, useLockers } from "../hooks/queries";
import { formatMm } from "../lib/cabinet";
import { useT } from "../i18n";
import { formatEpoch, lockerTone, shipmentTone } from "../lib/labels";

export function OverviewPage() {
  const t = useT();
  const lockers = useLockers();
  const shipments = useActiveShipments();
  const cabinet = useCabinet();
  const { selected, select } = useCabinetFocus();
  const slots = lockers.data ?? [];
  const count = (pred: (s: (typeof slots)[number]) => boolean) => slots.filter(pred).length;
  const lastUpdate = Math.max(0, ...slots.map((s) => s.last_update));

  const tiles = [
    { label: t("overview.empty"), value: count((s) => s.status === "EMPTY"), tone: "ok" },
    { label: t("overview.occupied"), value: count((s) => s.status === "OCCUPIED"), tone: "info" },
    { label: t("overview.active"), value: shipments.data?.length ?? 0, tone: "neutral" },
    // A fault shipment needs an admin even when the device reports the compartment as empty.
    { label: t("overview.attention"), value: count((s) => s.status === "FAULT" || s.status === "EXPIRED")
      + (shipments.data ?? []).filter((s) => s.state === "fault").length, tone: "bad" },
  ];

  return (
    <>
      <PageHeader title={t("nav.overview")} subtitle={t("overview.subtitle", { time: formatEpoch(lastUpdate) })}
        actions={<Link className="btn primary" to="/deposit"><Icon name="package" /> {t("nav.deposit")}</Link>} />
      <ErrorNote error={lockers.error} />

      <div className="tiles">
        {tiles.map((t) => (
          <div key={t.label} className={`tile tone-${t.tone}`}><span>{t.label}</span><strong>{t.value}</strong></div>
        ))}
      </div>

      <section className="card">
        <div className="card-head"><h2>{t("overview.compartments")}</h2><span className="hint">{t("overview.selectHint")}</span></div>
        <div className="slot-grid">
          {(cabinet.data?.compartments ?? []).map((c) => {
            const slot = slots.find((s) => s.slot_id === c.slot_id);
            const status = slot?.status ?? "UNKNOWN";
            const shipment = shipments.data?.find((s) => s.slot_id === c.slot_id);
            return (
              <button key={c.slot_id} className={`slot-card${selected === c.slot_id ? " selected" : ""}`}
                onClick={() => select(selected === c.slot_id ? null : c.slot_id)}>
                <div className="row between"><strong>{t("slot.title", { id: c.slot_id })}</strong><Badge tone={lockerTone[status]}>{t(`lockerStatus.${status}`)}</Badge></div>
                <span className="hint">{formatMm(c)}</span>
                <div className="slot-meta">
                  <span>{t(slot?.door === "OPEN" ? "overview.doorOpen" : "overview.doorClosed")}</span>
                  <span>{t(slot?.package ? "overview.parcel" : "overview.noParcel")}</span>
                  {slot && isStale(slot) && <Badge tone="warn">{t("common.staleData")}</Badge>}
                </div>
                {shipment && <span className="hint">{t("overview.order", { state: t(`shipmentState.${shipment.state}`) })}</span>}
              </button>
            );
          })}
        </div>
      </section>

      <section className="card">
        <div className="card-head"><h2>{t("overview.recent")}</h2><Link to="/shipments">{t("overview.seeAll")}</Link></div>
        {shipments.data?.length ? (
          <table className="table">
            <thead><tr><th>{t("table.slot")}</th><th>{t("table.state")}</th><th>{t("table.recipient")}</th><th>{t("table.expires")}</th></tr></thead>
            <tbody>
              {shipments.data.slice(0, 5).map((s) => (
                <tr key={s.shipment_id}>
                  <td>{s.slot_id}</td>
                  <td><Badge tone={shipmentTone[s.state]}>{t(`shipmentState.${s.state}`)}</Badge></td>
                  <td>{s.receiver_email ?? s.receiver_phone ?? "—"}</td>
                  <td>{formatEpoch(s.expires_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p className="empty">{t("overview.noShipments")}</p>}
      </section>
    </>
  );
}
