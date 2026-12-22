import { useState } from "react";
import { useAuth } from "../auth/AuthContext";
import { Badge } from "../components/Badge";
import { ErrorNote } from "../components/ErrorNote";
import { useForceOpen, useLockers } from "../hooks/queries";
import { formatEpoch, lockerStatusLabel } from "../lib/labels";
import type { LockerSlot } from "../api/types";

/** Telemetry older than this is shown as possibly stale (backend allocates only from
 *  snapshots <= 60 s old, see DEVICE_SNAPSHOT_MAX_AGE). */
const STALE_SECONDS = 60;

function LockerCard({ slot }: { slot: LockerSlot }) {
  const { hasRole } = useAuth();
  const forceOpen = useForceOpen();
  const [asking, setAsking] = useState(false);
  const [reason, setReason] = useState("");

  const label = lockerStatusLabel[slot.status] ?? { text: slot.status, tone: "neutral" as const };
  const stale = slot.last_update > 0 && Date.now() / 1000 - slot.last_update > STALE_SECONDS;

  return (
    <article className="card locker">
      <header>
        <h2>Ngăn {slot.slot_id}</h2>
        <Badge tone={label.tone}>{label.text}</Badge>
      </header>
      <dl>
        <dt>Cửa</dt><dd>{slot.door === "OPEN" ? "Đang mở" : "Đã đóng"}</dd>
        <dt>Khóa</dt><dd>{slot.lock === "UNLOCKED" ? "Đang mở khóa" : "Đã khóa"}</dd>
        <dt>Hàng</dt><dd>{slot.package ? "Có" : "Không"}</dd>
        <dt>Wi-Fi</dt><dd>{slot.rssi ? `${slot.rssi} dBm` : "—"}</dd>
        <dt>Cập nhật</dt><dd>{formatEpoch(slot.last_update)} {stale && <Badge tone="warn">có thể đã cũ</Badge>}</dd>
      </dl>

      {hasRole("admin") && (
        asking ? (
          <form className="inline" onSubmit={(e) => {
            e.preventDefault();
            forceOpen.mutate({ slotId: slot.slot_id, reason: reason.trim() || "Admin service opening" },
              { onSuccess: () => { setAsking(false); setReason(""); } });
          }}>
            <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Lý do mở cưỡng bức" maxLength={300} autoFocus />
            <button className="danger" disabled={forceOpen.isPending}>Gửi lệnh mở</button>
            <button type="button" className="ghost" onClick={() => setAsking(false)}>Hủy</button>
          </form>
        ) : (
          <button className="danger ghost" onClick={() => { forceOpen.reset(); setAsking(true); }}>Mở cưỡng bức…</button>
        )
      )}
      <ErrorNote error={forceOpen.error} />
      {forceOpen.isSuccess && (
        <p className="muted">Đã gửi lệnh (mã {forceOpen.data.command_id.slice(0, 8)}). Trạng thái ngăn sẽ đổi khi thiết bị xác nhận — lệnh được nhận chưa có nghĩa là cửa đã mở.</p>
      )}
    </article>
  );
}

export function LockersPage() {
  const { data, error, isLoading } = useLockers();
  return (
    <>
      <h1>Tủ khóa</h1>
      <p className="muted">Trạng thái quan sát gần nhất từ thiết bị (tự làm mới mỗi 3 giây); không đảm bảo thiết bị đang kết nối.</p>
      {isLoading && <p className="muted">Đang tải…</p>}
      <ErrorNote error={error} />
      <div className="grid">{data?.map((s) => <LockerCard key={s.slot_id} slot={s} />)}</div>
    </>
  );
}
