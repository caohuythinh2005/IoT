import { useState } from "react";
import { ErrorNote } from "../components/ErrorNote";
import { useLogs } from "../hooks/queries";
import { formatUtcIso } from "../lib/labels";

export function AdminLogsPage() {
  const [limit, setLimit] = useState(50);
  const { data, error, isLoading } = useLogs(limit);
  return (
    <>
      <h1>Nhật ký thao tác</h1>
      <label className="inline">Số dòng
        <select value={limit} onChange={(e) => setLimit(Number(e.target.value))}>
          {[50, 100, 200, 500].map((n) => <option key={n}>{n}</option>)}
        </select>
      </label>
      {isLoading && <p className="muted">Đang tải…</p>}
      <ErrorNote error={error} />
      {data && (
        <table>
          <thead><tr><th>#</th><th>Thời gian</th><th>Sự kiện</th><th>Ngăn</th><th>Chi tiết</th></tr></thead>
          <tbody>
            {data.map((l) => (
              <tr key={l.id}>
                <td>{l.id}</td><td>{formatUtcIso(l.timestamp)}</td><td className="mono">{l.event_type}</td>
                <td>{l.slot_id ?? "—"}</td><td>{l.details ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
