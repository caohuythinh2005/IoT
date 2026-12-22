import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import type { DepositResponse } from "../api/types";
import { Badge } from "../components/Badge";
import { useCabinetFocus, type SlotMark } from "../components/CabinetContext";
import { CabinetView } from "../components/CabinetView";
import { ErrorNote } from "../components/ErrorNote";
import { Icon } from "../components/Icon";
import { PageHeader } from "../components/PageHeader";
import { ItemRecognizer } from "../features/ItemRecognizer";
import { useActiveShipments, useCabinet, useCommandResult, useDeposit, useLockers } from "../hooks/queries";
import { CLEARANCE_MM, formatMm, recommend, type ItemSize } from "../lib/cabinet";
import type { ItemKind } from "../lib/items";
import { useT } from "../i18n";
import { commandTone, isKnownCommandResult, shipmentTone } from "../lib/labels";

/** Active shipments still hold their compartment even when the device reports it empty. */
const HOLDING = new Set(["pending", "ready", "reserved", "opening"]);

/** The deposit response carries NO pickup code and does not mean the door opened.
 *  This panel follows the shipment until the device confirms the parcel is inside. */
function Tracker({ deposit, onNew }: { deposit: DepositResponse; onNew: () => void }) {
  const t = useT();
  const command = useCommandResult(deposit.command_id);
  const shipments = useActiveShipments();
  const shipment = shipments.data?.find((s) => s.shipment_id === deposit.shipment_id);
  const result = command.data?.result ?? "unknown_or_pending";
  const cmd = isKnownCommandResult(result)
    ? { text: t(`commandResult.${result}`), tone: commandTone[result] } : { text: result, tone: "neutral" as const };
  const accepted = command.data?.result === "accepted";
  const inside = shipment && shipment.state !== "pending";

  return (
    <section className="card">
      <div className="card-head"><h2>{t("deposit.granted", { id: deposit.slot_id })}</h2>
        <button className="btn ghost sm" onClick={onNew}>{t("deposit.another")}</button></div>
      <ol className="timeline">
        <li className="done"><strong>{t("deposit.tlGranted")}</strong><span>{t("deposit.tlGrantedText", { id: deposit.slot_id })}</span></li>
        <li className={accepted ? "done" : "active"}><strong>{t("deposit.tlUnlock")}</strong>
          <span><Badge tone={cmd.tone}>{cmd.text}</Badge></span></li>
        <li className={inside ? "done" : accepted ? "active" : ""}><strong>{t("deposit.tlPlace")}</strong>
          <span>{t("deposit.tlPlaceText", { id: deposit.slot_id })}</span></li>
        <li className={inside ? "done" : ""}><strong>{t("deposit.tlCode")}</strong>
          <span>{shipment ? <><Badge tone={shipmentTone[shipment.state]}>{t(`shipmentState.${shipment.state}`)}</Badge>{" "}
            {t(`shipmentHint.${shipment.state}`)}</> : t("deposit.gone")}</span></li>
      </ol>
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

  const [item, setItem] = useState<{ label: string; confidence?: number } | null>(null);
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

  function pick(kind: ItemKind, confidence?: number) {
    setItem({ label: t(`items.${kind.id}`), confidence });
    setSize(kind.size);
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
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

  const best = cabinet.data?.compartments.find((c) => c.slot_id === chosen);
  const bestFit = rec?.slots.find((s) => s.slot_id === chosen);

  return (
    <>
      <PageHeader title={t("nav.deposit")} subtitle={t("deposit.subtitle")} />
      <div className="deposit">
        <section className="card step">
          <div className="step-head"><span className="step-num">1</span><div><h2>{t("deposit.step1")}</h2>
            <p className="hint">{t("deposit.step1Hint")}</p></div></div>
          <ItemRecognizer onPick={pick} />
          <div className="size-box">
            <div className="row between">
              <strong>{item ? <>{t("deposit.sizeOf", { item: item.label })}{item.confidence !== undefined &&
                <span className="hint"> · {t("deposit.confidence", { pct: Math.round(item.confidence * 100) })}</span>}</>
                : t("deposit.sizeTitle")}</strong>
              <span className="hint">{t("deposit.sizeUnit")}</span>
            </div>
            <div className="size-fields">
              {SIZE_FIELDS.map(([key, text]) => (
                <label key={key}>{t(`deposit.${text}`)}
                  <input type="number" min={1} max={3000} inputMode="numeric" value={size[key] || ""}
                    onChange={(e) => { setSize({ ...size, [key]: Number(e.target.value) }); if (!item) setItem({ label: t("deposit.manual") }); }} />
                </label>
              ))}
            </div>
            <label className="check"><input type="checkbox" checked={upright} onChange={(e) => setUpright(e.target.checked)} />
              {t("deposit.upright")}</label>
          </div>
        </section>

        <section className="card step">
          <div className="step-head"><span className="step-num">2</span><div><h2>{t("deposit.step2")}</h2>
            <p className="hint">{t("deposit.step2Hint", { mm: CLEARANCE_MM })}</p></div></div>
          {cabinet.data && (
            <div className="deposit-cabinet">
              <CabinetView layout={cabinet.data} lockers={lockers.data ?? []} marks={marks} selected={chosen}
                onSelect={(id) => usable(id) && select(id)} />
            </div>
          )}
          {!sized ? <p className="callout">{t("deposit.needSize")}</p>
            : best && bestFit ? (
              <div className="callout ok"><Icon name="check" />
                <div><strong>{t("deposit.bestSlot", { id: best.slot_id })}</strong> · {t("deposit.inner", { size: formatMm(best) })}
                  {" · "}{t("deposit.fill", { pct: Math.round(bestFit.fill * 100) })}
                  {selected === best.slot_id && rec?.best !== best.slot_id && <span className="hint"> {t("deposit.manualPick")}</span>}</div></div>
            ) : (
              <div className="callout bad"><Icon name="alert" />
                <div>{t(rec?.allBusy ? "deposit.allBusy" : "deposit.tooLarge")}</div></div>
            )}
        </section>

        <form className="card step" onSubmit={onSubmit}>
          <div className="step-head"><span className="step-num">3</span><div><h2>{t("deposit.step3")}</h2>
            <p className="hint">{t("deposit.step3Hint")}</p></div></div>
          <div className="form-grid">
            <label>{t("deposit.phone")}
              <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="tel" maxLength={32} required placeholder="09xx xxx xxx" />
            </label>
            {/* The backend returns 422 without an email (the code is delivered by email), so require it. */}
            <label>{t("deposit.email")}
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} required placeholder="nguoinhan@example.com" />
            </label>
          </div>
          <ErrorNote error={deposit.error} />
          <div className="row end">
            <button className="btn primary" disabled={deposit.isPending || !chosen}>
              <Icon name="package" size={16} />
              {deposit.isPending ? t("deposit.submitting") : chosen ? t("deposit.submit", { id: chosen }) : t("deposit.noSlot")}
            </button>
          </div>
        </form>
      </div>
    </>
  );
}
