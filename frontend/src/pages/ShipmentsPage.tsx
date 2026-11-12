import { Badge } from "../components/Badge";
import { ErrorNote } from "../components/ErrorNote";
import { useActiveShipments } from "../hooks/queries";
import { formatEpoch, shipmentStateLabel } from "../lib/labels";

export function ShipmentsPage() {
  const { data, error, isLoading } = useActiveShipments();
  return (
    <>
      <h1>Đơn đang xử lý</h1>
      <p className="muted">Không gồm đơn đã hoàn tất hoặc đã hủy. Mã lấy hàng không bao giờ được hiển thị ở đây.</p>
      {isLoading && <p className="muted">Đang tải…</p>}
      <ErrorNote error={error} />
      {data && data.length === 0 && <p className="muted">Không có đơn nào đang xử lý.</p>}
      {data && data.length > 0 && (
        <table>
          <thead><tr><th>Ngăn</th><th>Trạng thái</th><th>SĐT người nhận</th><th>Email</th><th>Mã hết hạn</th><th>Mã đơn</th></tr></thead>
          <tbody>
            {data.map((s) => {
              const label = shipmentStateLabel[s.state] ?? { text: s.state, hint: "", tone: "neutral" as const };
              return (
                <tr key={s.shipment_id}>
                  <td>{s.slot_id}</td>
                  <td><Badge tone={label.tone}>{label.text}</Badge>{label.hint && <div className="muted small">{label.hint}</div>}</td>
                  <td>{s.receiver_phone ?? "—"}</td>
                  <td>{s.receiver_email ?? "—"}</td>
                  <td>{formatEpoch(s.expires_at)}</td>
                  <td className="mono">{s.shipment_id.slice(0, 8)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </>
  );
}
