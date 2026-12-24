import { useState } from "react";
import { Badge } from "../components/Badge";
import { useCabinetFocus } from "../components/CabinetContext";
import { ErrorNote } from "../components/ErrorNote";
import { Icon } from "../components/Icon";
import { PageHeader } from "../components/PageHeader";
import { useActiveShipments } from "../hooks/queries";
import { useT } from "../i18n";
import { formatEpoch, shipmentTone } from "../lib/labels";

export function ShipmentsPage() {
  const t = useT();
  const { data, error, isLoading } = useActiveShipments();
  const { select } = useCabinetFocus();
  const [query, setQuery] = useState("");
  const q = query.trim().toLowerCase();
  const rows = (data ?? []).filter((s) => !q || [s.receiver_email, s.receiver_phone, String(s.slot_id), s.shipment_id]
    .some((v) => v?.toLowerCase().includes(q)));

  return (
    <>
      <PageHeader title={t("nav.shipments")} subtitle={t("shipments.subtitle")} />
      <ErrorNote error={error} />
      <section className="card">
        <div className="card-head">
          <label className="search"><Icon name="search" size={16} />
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t("shipments.search")} />
          </label>
          <span className="hint">{t("shipments.count", { count: rows.length })}</span>
        </div>
        {isLoading ? <p className="empty">{t("common.loading")}</p> : rows.length === 0 ? <p className="empty">{t("shipments.none")}</p> : (
          <table className="table">
            <thead><tr><th>{t("table.slot")}</th><th>{t("table.state")}</th><th>{t("table.recipient")}</th><th>{t("table.expires")}</th><th>{t("table.id")}</th></tr></thead>
            <tbody>
              {rows.map((s) => {
                const hint = t(`shipmentHint.${s.state}`);
                return (
                  <tr key={s.shipment_id} onClick={() => select(s.slot_id)} className="clickable">
                    <td><span className="slot-chip">{s.slot_id}</span></td>
                    <td><Badge tone={shipmentTone[s.state]}>{t(`shipmentState.${s.state}`)}</Badge>{hint && <div className="hint">{hint}</div>}
                      {s.delivery_overdue && <div><Badge tone="bad">{t("shipments.sendFailed")}</Badge></div>}</td>
                    <td>{s.receiver_email ?? "—"}<div className="hint">{s.receiver_phone ?? ""}</div></td>
                    <td>{formatEpoch(s.expires_at)}</td>
                    <td className="mono">{s.shipment_id.slice(0, 8)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}
