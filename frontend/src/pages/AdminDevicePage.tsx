import { Badge } from "../components/Badge";
import { ErrorNote } from "../components/ErrorNote";
import { useDevice } from "../hooks/queries";
import { formatUtcIso, parseUtcIso } from "../lib/labels";

const ONLINE_WITHIN_MS = 2 * 60_000;

export function AdminDevicePage() {
  const { data, error, isLoading } = useDevice();
  const ageMs = data?.last_heartbeat ? Date.now() - parseUtcIso(data.last_heartbeat).getTime() : Infinity;

  return (
    <>
      <h1>Thiết bị</h1>
      {isLoading && <p className="muted">Đang tải…</p>}
      <ErrorNote error={error} />
      {data === null && <p className="muted">Chưa có thiết bị nào đăng ký (thiết bị chưa gửi telemetry).</p>}
      {data && (
        <section className="card narrow">
          <dl>
            <dt>Mã thiết bị</dt><dd className="mono">{data.device_id}</dd>
            <dt>Firmware</dt><dd>{data.fw_ver ?? "—"}</dd>
            <dt>Số ngăn</dt><dd>{data.total_slots}</dd>
            <dt>Heartbeat cuối</dt>
            <dd>
              {formatUtcIso(data.last_heartbeat)}{" "}
              <Badge tone={ageMs < ONLINE_WITHIN_MS ? "ok" : "bad"}>{ageMs < ONLINE_WITHIN_MS ? "đang hoạt động" : "mất tín hiệu"}</Badge>
            </dd>
          </dl>
        </section>
      )}
    </>
  );
}
