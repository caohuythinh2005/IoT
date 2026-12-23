import { useState } from "react";
import { ErrorNote } from "../components/ErrorNote";
import { PageHeader } from "../components/PageHeader";
import { useLogs } from "../hooks/queries";
import { useT, type MessageKey } from "../i18n";
import { formatUtcIso } from "../lib/labels";

export function AdminLogsPage() {
  const t = useT();
  const [limit, setLimit] = useState(50);
  const { data, error, isLoading } = useLogs(limit);
  /** Unknown event types are shown as their raw code. */
  const kind = (type: string) => {
    const key = `logs.kind.${type}` as MessageKey;
    const text = t(key);
    return text === key ? type : text;
  };
  return (
    <>
      <PageHeader title={t("logs.title")} subtitle={t("logs.subtitle")}
        actions={<label className="inline">{t("logs.rows")}
          <select value={limit} onChange={(e) => setLimit(Number(e.target.value))}>
            {[50, 100, 200, 500].map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>} />
      <ErrorNote error={error} />
      <section className="card">
      {isLoading && <p className="empty">{t("common.loading")}</p>}
      {data?.length === 0 && <p className="empty">{t("logs.empty")}</p>}
      {!!data?.length && (
        <table className="table">
          <thead><tr><th>#</th><th>{t("logs.time")}</th><th>{t("logs.event")}</th><th>{t("logs.slot")}</th><th>{t("logs.details")}</th></tr></thead>
          <tbody>
            {data.map((l) => (
              <tr key={l.id}>
                <td>{l.id}</td><td>{formatUtcIso(l.timestamp)}</td><td title={l.event_type}>{kind(l.event_type)}</td>
                <td>{l.slot_id ?? "—"}</td><td>{l.details ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      </section>
    </>
  );
}
