import { useEffect, useMemo, useState } from "react";
import type { CabinetLayout, Compartment, ControlColumn } from "../api/types";
import { CabinetView } from "../components/CabinetView";
import { ErrorNote } from "../components/ErrorNote";
import { Icon } from "../components/Icon";
import { PageHeader } from "../components/PageHeader";
import { useCabinet, useLockers, useSaveCabinet } from "../hooks/queries";
import { useT, type MessageKey, type Params } from "../i18n";
import { CABINET_PRESETS, volumeLitres } from "../lib/cabinet";
import { formatUtcIso } from "../lib/labels";

type Problem = [MessageKey, Params?];

/** Mirrors the backend check (app/services/cabinet.py) so mistakes show while editing. */
function validate(layout: CabinetLayout, max: number): Problem[] {
  const problems: Problem[] = [];
  if (layout.compartments.length === 0) problems.push(["setup.errEmpty"]);
  const seen = new Set<number>();
  const taken = new Set<string>();
  for (const c of layout.compartments) {
    if (seen.has(c.slot_id)) problems.push(["setup.errDuplicate", { id: c.slot_id }]);
    seen.add(c.slot_id);
    if (c.slot_id < 1 || c.slot_id > max) problems.push(["setup.maxReached", { max }]);
    if (!(c.width_mm > 0 && c.height_mm > 0 && c.depth_mm > 0)) problems.push(["setup.errSize", { id: c.slot_id }]);
    if (c.row + c.row_span > layout.rows || c.col + c.col_span > layout.columns) {
      problems.push(["setup.errOutside", { id: c.slot_id, rows: layout.rows, cols: layout.columns }]);
      continue;
    }
    let overlap = false;
    for (let r = c.row; r < c.row + c.row_span; r++) {
      for (let k = c.col; k < c.col + c.col_span; k++) {
        const cell = `${r}:${k}`;
        if (taken.has(cell)) overlap = true;
        taken.add(cell);
      }
    }
    if (overlap) problems.push(["setup.errOverlap", { id: c.slot_id }]);
  }
  return problems;
}

const toLayout = ({ name, variant, rows, columns, control_column, compartments }: CabinetLayout): CabinetLayout =>
  ({ name, variant, rows, columns, control_column, compartments: compartments.map((c) => ({ ...c })) });

const NUMERIC: { key: keyof Compartment; label: MessageKey; min: number; max: number; step?: number }[] = [
  { key: "row", label: "setup.colRow", min: 1, max: 12 },
  { key: "col", label: "setup.colCol", min: 1, max: 12 },
  { key: "row_span", label: "setup.colRowSpan", min: 1, max: 12 },
  { key: "col_span", label: "setup.colColSpan", min: 1, max: 12 },
  { key: "width_mm", label: "setup.colWidth", min: 1, max: 5000, step: 0.5 },
  { key: "height_mm", label: "setup.colHeight", min: 1, max: 5000, step: 0.5 },
  { key: "depth_mm", label: "setup.colDepth", min: 1, max: 5000, step: 0.5 },
];

export function CabinetSetupPage() {
  const t = useT();
  const cabinet = useCabinet();
  const lockers = useLockers();
  const save = useSaveCabinet();
  const [draft, setDraft] = useState<CabinetLayout | null>(null);

  // Start from the saved layout, and again after a save; a background refetch of the
  // same version must not wipe edits in progress.
  const version = cabinet.data ? cabinet.data.updated_at ?? "default" : null;
  useEffect(() => {
    if (cabinet.data) setDraft(toLayout(cabinet.data));
  }, [version]);

  const max = cabinet.data?.max_compartments ?? 0;
  const problems = useMemo(() => (draft ? validate(draft, max) : []), [draft, max]);
  const dirty = !!draft && !!cabinet.data && JSON.stringify(draft) !== JSON.stringify(toLayout(cabinet.data));

  if (!draft) return <><PageHeader title={t("nav.cabinet")} /><ErrorNote error={cabinet.error} /></>;
  // Narrowed copy: closures below do not see the null check on `draft`.
  const layout: CabinetLayout = draft;

  const update = (patch: Partial<CabinetLayout>) => { save.reset(); setDraft({ ...layout, ...patch }); };
  const updateSlot = (index: number, patch: Partial<Compartment>) =>
    update({ compartments: layout.compartments.map((c, i) => (i === index ? { ...c, ...patch } : c)) });
  const nextId = () => Array.from({ length: max },(_, i) => i + 1)
    .find((id) => !layout.compartments.some((c) => c.slot_id === id));
  const template = layout.compartments[layout.compartments.length - 1] ?? CABINET_PRESETS[0].compartments[0];

  function addAt(row: number, col: number) {
    const id = nextId();
    if (id === undefined) return;
    update({ compartments: [...layout.compartments, { ...template, slot_id: id, row, col, row_span: 1, col_span: 1 }]
      .sort((a, b) => a.slot_id - b.slot_id) });
  }

  function addFirstFree() {
    for (let r = 0; r < layout.rows; r++) {
      for (let k = 0; k < layout.columns; k++) {
        const used = layout.compartments.some((c) => r >= c.row && r < c.row + c.row_span && k >= c.col && k < c.col + c.col_span);
        if (!used) { addAt(r, k); return; }
      }
    }
    update({ rows: Math.min(12, layout.rows + 1) });
  }

  const presetName = (variant: string) => {
    const key = `setup.presetNames.${variant}` as MessageKey;
    const text = t(key);
    return text === key ? variant : text;
  };

  return (
    <>
      <PageHeader title={t("nav.cabinet")} subtitle={t("setup.subtitle")}
        actions={<>
          {dirty && <span className="pill warn">{t("setup.unsaved")}</span>}
          <button className="btn ghost" disabled={!dirty || save.isPending}
            onClick={() => cabinet.data && setDraft(toLayout(cabinet.data))}>{t("setup.revert")}</button>
          <button className="btn primary" disabled={!dirty || problems.length > 0 || save.isPending}
            onClick={() => save.mutate(layout)}>
            <Icon name="check" size={16} />{t(save.isPending ? "setup.saving" : "setup.save")}
          </button>
        </>} />
      <ErrorNote error={save.error} />
      {save.isSuccess && <p className="callout ok"><Icon name="check" />{t("setup.saved")}</p>}

      <div className="setup">
        <div className="stack">
          <section className="card">
            <h2>{t("setup.presets")}</h2>
            <div className="preset-grid">
              {CABINET_PRESETS.filter((p) => p.compartments.length <= max).map((p) => (
                <button key={p.variant} type="button" className={`preset${layout.variant === p.variant ? " active" : ""}`}
                  onClick={() => update({ ...toLayout(p), name: presetName(p.variant) })}>
                  <strong>{presetName(p.variant)}</strong>
                  <span>{t("setup.presetInfo", { rows: p.rows, cols: p.columns, count: p.compartments.length })}</span>
                </button>
              ))}
            </div>
          </section>

          <section className="card">
            <h2>{t("setup.general")}</h2>
            <div className="form-grid">
              <label>{t("setup.name")}
                <input value={layout.name} maxLength={80} onChange={(e) => update({ name: e.target.value, variant: "custom" })} />
              </label>
              <label>{t("setup.control")}
                <select value={layout.control_column} onChange={(e) => update({ control_column: e.target.value as ControlColumn })}>
                  <option value="left">{t("setup.controlLeft")}</option>
                  <option value="right">{t("setup.controlRight")}</option>
                  <option value="none">{t("setup.controlNone")}</option>
                </select>
              </label>
              <label>{t("setup.rows")}
                <input type="number" min={1} max={12} value={layout.rows}
                  onChange={(e) => update({ rows: Math.max(1, Math.min(12, Number(e.target.value))), variant: "custom" })} />
              </label>
              <label>{t("setup.columns")}
                <input type="number" min={1} max={12} value={layout.columns}
                  onChange={(e) => update({ columns: Math.max(1, Math.min(12, Number(e.target.value))), variant: "custom" })} />
              </label>
            </div>
          </section>

          <section className="card">
            <div className="card-head">
              <div><h2>{t("setup.compartments")}</h2><p className="hint">{t("setup.unitsHint")}</p></div>
              <button className="btn ghost sm" disabled={nextId() === undefined} onClick={addFirstFree}>+ {t("setup.add")}</button>
            </div>
            <div className="table-scroll">
              <table className="table compact">
                <thead><tr><th>{t("setup.colSlot")}</th>{NUMERIC.map((n) => <th key={n.key}>{t(n.label)}</th>)}<th>{t("setup.colVolume")}</th><th /></tr></thead>
                <tbody>
                  {layout.compartments.map((c, i) => (
                    <tr key={i}>
                      <td>
                        <select value={c.slot_id} onChange={(e) => updateSlot(i, { slot_id: Number(e.target.value) })}>
                          {Array.from({ length: max },(_, n) => <option key={n} value={n + 1}>{n + 1}</option>)}
                        </select>
                      </td>
                      {NUMERIC.map((n) => {
                        // Rows and columns are 0-based in the API, 1-based on screen.
                        const shift = n.key === "row" || n.key === "col" ? 1 : 0;
                        return (
                          <td key={n.key}>
                            <input type="number" min={n.min} max={n.max} step={n.step ?? 1} value={c[n.key] + shift}
                              onChange={(e) => updateSlot(i, { [n.key]: Number(e.target.value) - shift })} />
                          </td>
                        );
                      })}
                      <td className="hint">{volumeLitres(c).toFixed(1)}</td>
                      <td><button className="icon-btn" title={t("common.remove")} aria-label={t("common.remove")}
                        onClick={() => update({ compartments: layout.compartments.filter((_, j) => j !== i) })}>
                        <Icon name="x" size={16} /></button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="hint">{t("setup.addHint")} {t("setup.maxReached", { max })}</p>
          </section>
        </div>

        <section className="card preview-card">
          <h2>{t("setup.preview")}</h2>
          <CabinetView layout={layout} lockers={lockers.data ?? []} showGrid onCellClick={addAt} />
          {problems.length > 0 && (
            <ul className="problems">{problems.map(([key, params], i) => <li key={i}><Icon name="alert" size={15} />{t(key, params)}</li>)}</ul>
          )}
          <p className="hint">{cabinet.data?.updated_at
            ? t("setup.savedBy", { time: formatUtcIso(cabinet.data.updated_at), user: cabinet.data.updated_by ?? "—" })
            : t("setup.neverSaved")}</p>
        </section>
      </div>
    </>
  );
}
