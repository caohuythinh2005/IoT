import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import type { DepositResponse } from "../api/types";
import { Badge } from "../components/Badge";
import { useCabinetFocus, type SlotMark } from "../components/CabinetContext";
import { ErrorNote } from "../components/ErrorNote";
import { Icon } from "../components/Icon";
import { PageHeader } from "../components/PageHeader";
import { useActiveShipments, useCabinet, useCommandResult, useDeposit, useLockers, useShipment } from "../hooks/queries";
import { CLEARANCE_MM, formatMm, recommend, type ItemSize } from "../lib/cabinet";
import { PARCEL_PRESETS, type ItemId, type ParcelPreset } from "../lib/items";
import { useT } from "../i18n";
import { commandTone, isKnownCommandResult, shipmentTone } from "../lib/labels";
import { askNotificationPermission } from "../lib/watchlist";

/** Active shipments still hold their compartment even when the device reports it empty. */
const HOLDING = new Set(["pending", "ready", "reserved", "opening"]);

/** States reached only after the device confirmed the parcel was inside. */
const PLACED = new Set(["ready", "reserved", "opening", "completed"]);

/** The deposit response carries NO pickup code and does not mean the door opened.
 *  This panel follows the shipment until the device confirms the parcel is inside. */
function Tracker({ deposit, onNew }: { deposit: DepositResponse; onNew: () => void }) {
  const t = useT();
  const command = useCommandResult(deposit.command_id);
  const tracked = useShipment(deposit.shipment_id);
  const shipment = tracked.data;
  const result = command.data?.result ?? "unknown_or_pending";
  const cmd = isKnownCommandResult(result)
    ? { text: t(`commandResult.${result}`), tone: commandTone[result] } : { text: result, tone: "neutral" as const };
  const accepted = command.data?.result === "accepted";
  const inside = !!shipment && PLACED.has(shipment.state);
  const waiting = !shipment || shipment.state === "pending";

  return (
    <section className="card">
      <div className="card-head"><h2>{t("deposit.granted", { id: deposit.slot_id })}</h2>
        <button className="btn ghost sm" onClick={onNew}>{t("deposit.another")}</button></div>
      <ol className="timeline">
        <li className="done"><strong>{t("deposit.tlGranted")}</strong><span>{t("deposit.tlGrantedText", { id: deposit.slot_id })}</span></li>
        <li className={accepted ? "done" : "active"}><strong>{t("deposit.tlUnlock")}</strong>
          <span><Badge tone={cmd.tone}>{cmd.text}</Badge></span></li>
        <li className={inside ? "done" : accepted && waiting ? "active" : ""}><strong>{t("deposit.tlPlace")}</strong>
          <span>{t("deposit.tlPlaceText", { id: deposit.slot_id })}</span></li>
        <li className={inside ? "done" : ""}><strong>{t("deposit.tlCode")}</strong>
          <span>{shipment ? <><Badge tone={shipmentTone[shipment.state]}>{t(`shipmentState.${shipment.state}`)}</Badge>{" "}
            {t(`shipmentHint.${shipment.state}`)}</> : null}</span></li>
      </ol>
      <ErrorNote error={tracked.error} />
      <p className="hint">{t("deposit.footer")} <Link to="/shipments">{t("deposit.seeShipments")}</Link></p>
    </section>
  );
}

const SIZE_FIELDS = [["length_mm", "length"], ["width_mm", "width"], ["height_mm", "height"]] as const satisfies readonly (readonly [keyof ItemSize, string])[];

export function DepositPage() {
  const t = useT();
  const deposit = useDeposit();
  const cabinet = useCabinet();
  const lockers = useLockers();
  const shipments = useActiveShipments();
  const { selected, select, setMarks } = useCabinetFocus();

  const [item, setItem] = useState<ItemId | "manual" | null>(null);
  const [size, setSize] = useState<ItemSize>({ length_mm: 0, width_mm: 0, height_mm: 0 });
  const [upright, setUpright] = useState(false);
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");

  const sized = size.length_mm > 0 && size.width_mm > 0 && size.height_mm > 0;
  const reserved = useMemo(() => new Set((shipments.data ?? []).filter((s) => HOLDING.has(s.state)).map((s) => s.slot_id)),
    [shipments.data]);
  const rec = useMemo(() => cabinet.data && sized
    ? recommend(size, cabinet.data, lockers.data ?? [], reserved, upright) : null,
  [cabinet.data, lockers.data, reserved, size, sized, upright]);

  const usable = (id: number | null) => !!rec && rec.slots.some((s) => s.slot_id === id && s.fits && s.free);
  const chosen = usable(selected) ? selected : rec?.best ?? null;

  const marks = useMemo(() => {
    if (!rec || deposit.data) return null;
    const m: Record<number, SlotMark> = {};
    for (const s of rec.slots) m[s.slot_id] = s.slot_id === chosen ? "best" : !s.fits ? "nofit" : s.free ? "fit" : "busy";
    return m;
  }, [rec, chosen, deposit.data]);

  useEffect(() => { setMarks(marks); }, [marks, setMarks]);
  useEffect(() => () => setMarks(null), [setMarks]);

  function pick(preset: ParcelPreset) {
    setItem(preset.id);
    setSize(preset.size);
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    askNotificationPermission();
    deposit.mutate({ receiver_phone: phone.trim(), receiver_email: email.trim() || undefined,
      slot_id: chosen ?? undefined }, { onSuccess: (d) => select(d.slot_id) });
  }

  function reset() {
    deposit.reset();
    setItem(null);
    setSize({ length_mm: 0, width_mm: 0, height_mm: 0 });
    setPhone("");
    setEmail("");
    select(null);
  }

  if (deposit.data) {
    return (<><PageHeader title={t("nav.deposit")} /><Tracker deposit={deposit.data} onNew={reset} /></>);
  }

  const bestFit = rec?.slots.find((s) => s.slot_id === chosen);
  const sizeOf = (id: number) => cabinet.data?.compartments.find((c) => c.slot_id === id);

  return (
    <>
      <PageHeader title={t("nav.deposit")} subtitle={t("deposit.subtitle")} />
      <div className="deposit">
        <div className="deposit-main">
          <section className="card">
            <div className="step-head"><span className="step-num">1</span><div><h2>{t("deposit.parcelTitle")}</h2>
              <p className="hint">{t("deposit.parcelHint")}</p></div></div>
            <div className="preset-grid">
              {PARCEL_PRESETS.map((p) => (
                <button key={p.id} type="button" className={`preset${item === p.id ? " active" : ""}`} onClick={() => pick(p)}>
                  <strong>{t(`items.${p.id}`)}</strong>
                  <span>{p.size.length_mm}×{p.size.width_mm}×{p.size.height_mm} mm</span>
                </button>
              ))}
            </div>
            <div className="size-box">
              <div className="row between">
                <strong>{item && item !== "manual" ? t("deposit.sizeOf", { item: t(`items.${item}`) })
                  : item ? t("deposit.sizeOf", { item: t("deposit.manual") }) : t("deposit.sizeTitle")}</strong>
                <span className="hint">{t("deposit.sizeUnit")}</span>
              </div>
              <div className="size-fields">
                {SIZE_FIELDS.map(([key, text]) => (
                  <label key={key}>{t(`deposit.${text}`)}
                    <input type="number" min={1} max={3000} inputMode="numeric" value={size[key] || ""}
                      onChange={(e) => { setSize({ ...size, [key]: Number(e.target.value) }); setItem("manual"); }} />
                  </label>
                ))}
              </div>
              <label className="check"><input type="checkbox" checked={upright} onChange={(e) => setUpright(e.target.checked)} />
                {t("deposit.upright")}</label>
            </div>
          </section>

          <form id="deposit-form" className="card" onSubmit={onSubmit}>
            <div className="step-head"><span className="step-num">2</span><div><h2>{t("deposit.recipientTitle")}</h2>
              <p className="hint">{t("deposit.recipientHint")}</p></div></div>
            <div className="form-grid">
              <label>{t("deposit.phone")}
                <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="tel" maxLength={32} required placeholder="09xx xxx xxx" />
              </label>
              {/* The backend returns 422 without an email (the code is delivered by email), so require it. */}
              <label>{t("deposit.email")}
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} required placeholder="nguoinhan@example.com" />
              </label>
            </div>
          </form>
        </div>

        <aside className="card deposit-summary">
          <div><h2>{t("deposit.slotTitle")}</h2><p className="hint">{t("deposit.slotHint", { mm: CLEARANCE_MM })}</p></div>
          {!sized ? <p className="callout">{t("deposit.needSize")}</p>
            : chosen && bestFit ? (
              <div className="pick-result">
                <span className="pick-num">{chosen}</span>
                <div>
                  <strong>{t("slot.title", { id: chosen })}</strong>
                  {selected === chosen && rec?.best !== chosen && <span className="hint"> {t("deposit.manualPick")}</span>}
                  <div className="hint">{sizeOf(chosen) && formatMm(sizeOf(chosen)!)}</div>
                  <div className="meter"><span style={{ width: `${Math.round(bestFit.fill * 100)}%` }} /></div>
                  <div className="hint">{t("deposit.fillShort", { pct: Math.round(bestFit.fill * 100) })}</div>
                </div>
              </div>
            ) : (
              <div className="callout bad"><Icon name="alert" />
                <div>{t(rec?.allBusy ? "deposit.allBusy" : "deposit.tooLarge")}</div></div>
            )}
          {rec && (
            <ul className="pick-list">
              {rec.slots.map((s) => {
                const mark = marks?.[s.slot_id] ?? "nofit";
                const c = sizeOf(s.slot_id);
                return (
                  <li key={s.slot_id}>
                    <button type="button" className={`pick-row mark-${mark}`} disabled={!usable(s.slot_id)}
                      onClick={() => select(s.slot_id)}>
                      <span className="pick-text"><strong>{t("slot.title", { id: s.slot_id })}</strong>
                        <span className="hint">{c && formatMm(c)}</span></span>
                      <span className="pick-mark">{t(`cabinet.mark.${mark}`)}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
          <ErrorNote error={deposit.error} />
          <button form="deposit-form" className="btn primary block" disabled={deposit.isPending || !chosen}>
            <Icon name="package" size={16} />
            {deposit.isPending ? t("deposit.submitting") : chosen ? t("deposit.submit", { id: chosen }) : t(sized ? "deposit.noSlot" : "deposit.sizeFirst")}
          </button>
        </aside>
      </div>
    </>
  );
}
