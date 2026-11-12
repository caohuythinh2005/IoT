import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Badge } from "../components/Badge";
import { ErrorNote } from "../components/ErrorNote";
import { useActiveShipments, useCommandResult, useDeposit } from "../hooks/queries";
import { commandResultLabel, shipmentStateLabel } from "../lib/labels";
import type { DepositResponse } from "../api/types";

/** The deposit response carries NO pickup code and does not mean the door opened.
 *  This panel follows the shipment until the device confirms the parcel is inside. */
function Tracker({ deposit }: { deposit: DepositResponse }) {
  const command = useCommandResult(deposit.command_id);
  const shipments = useActiveShipments();
  const shipment = shipments.data?.find((s) => s.shipment_id === deposit.shipment_id);

  const cmd = commandResultLabel[command.data?.result ?? "unknown_or_pending"]
    ?? { text: command.data?.result ?? "", tone: "neutral" as const };
  // `completed`/`cancelled` shipments drop out of /packages/active.
  const state = shipment ? shipmentStateLabel[shipment.state] : null;

  return (
    <section className="card">
      <h2>Ngăn {deposit.slot_id} đã được cấp</h2>
      <ol className="steps">
        <li>Lệnh gửi tới thiết bị: <Badge tone={cmd.tone}>{cmd.text}</Badge></li>
        <li>Trạng thái đơn: {state
          ? <><Badge tone={state.tone}>{state.text}</Badge> <span className="muted">{state.hint}</span></>
          : <span className="muted">Đơn không còn trong danh sách đang xử lý.</span>}</li>
      </ol>
      <p className="muted">
        Mã lấy hàng chỉ được gửi tới email người nhận sau khi cảm biến xác nhận hàng đã nằm trong ngăn.
        Người nhận nhập mã trên bàn phím của tủ — không có bước lấy hàng qua web.
      </p>
      <Link to="/shipments">Xem tất cả đơn đang xử lý →</Link>
    </section>
  );
}

export function DepositPage() {
  const deposit = useDeposit();
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    deposit.mutate({ receiver_phone: phone.trim(), receiver_email: email.trim() || undefined });
  }

  return (
    <>
      <h1>Gửi hàng</h1>
      <form className="card narrow" onSubmit={onSubmit}>
        <label>Số điện thoại người nhận
          <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="tel" maxLength={32} required />
        </label>
        {/* The backend returns 422 without an email (the code is delivered by email), so require it. */}
        <label>Email người nhận (nhận mã lấy hàng)
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} required />
        </label>
        <ErrorNote error={deposit.error} />
        <button disabled={deposit.isPending}>{deposit.isPending ? "Đang gửi yêu cầu…" : "Yêu cầu ngăn tủ"}</button>
      </form>
      {deposit.data && <Tracker deposit={deposit.data} />}
    </>
  );
}
