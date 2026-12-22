import type { CabinetLayout, LockerSlot } from "../api/types";
import { useT } from "../i18n";
import { lockerTone } from "../lib/labels";
import type { SlotMark } from "./CabinetContext";

interface Props {
  layout: CabinetLayout;
  lockers: LockerSlot[];
  selected?: number | null;
  marks?: Record<number, SlotMark> | null;
  onSelect?: (slot: number) => void;
  /** Smaller drawing for the side panel. */
  compact?: boolean;
  /** Editor mode: draw empty grid cells too. */
  showGrid?: boolean;
  onCellClick?: (row: number, col: number) => void;
}

/** Front view of the cabinet: compartments placed on the layout grid, plus the control column
 *  with the LCD and keypad on the side it is built on. */
export function CabinetView({ layout, lockers, selected, marks, onSelect, compact, showGrid, onCellClick }: Props) {
  const t = useT();
  const byId = new Map(lockers.map((l) => [l.slot_id, l]));
  const cells: { row: number; col: number }[] = [];
  if (showGrid) {
    const used = new Set<string>();
    for (const c of layout.compartments) {
      for (let r = c.row; r < c.row + c.row_span; r++) {
        for (let k = c.col; k < c.col + c.col_span; k++) used.add(`${r}:${k}`);
      }
    }
    for (let r = 0; r < layout.rows; r++) {
      for (let k = 0; k < layout.columns; k++) if (!used.has(`${r}:${k}`)) cells.push({ row: r, col: k });
    }
  }

  const control = layout.control_column !== "none" && (
    <div className="cab-control" aria-label={t("cabinet.controlColumn")}>
      <div className="cab-lcd"><span>SMART</span><span>LOCKER</span></div>
      <div className="cab-keypad">{Array.from({ length: 16 }, (_, i) => <i key={i} />)}</div>
      <div className="cab-led" />
    </div>
  );

  return (
    <div className={`cabinet${compact ? " compact" : ""}`}>
      <div className="cab-body">
        {layout.control_column === "left" && control}
        <div className="cab-grid" style={{
          gridTemplateColumns: `repeat(${layout.columns}, 1fr)`,
          gridTemplateRows: `repeat(${layout.rows}, 1fr)`,
        }}>
          {layout.compartments.map((c) => {
            const slot = byId.get(c.slot_id);
            const status = slot?.status ?? "UNKNOWN";
            const label = { text: t(`lockerStatus.${status}`), tone: lockerTone[status] };
            const mark = marks?.[c.slot_id];
            const open = slot?.door === "OPEN";
            return (
              <button key={c.slot_id} type="button"
                className={`cab-door tone-${label.tone}${open ? " open" : ""}${selected === c.slot_id ? " selected" : ""}${mark ? ` mark-${mark}` : ""}`}
                style={{ gridRow: `${c.row + 1} / span ${c.row_span}`, gridColumn: `${c.col + 1} / span ${c.col_span}` }}
                onClick={() => onSelect?.(c.slot_id)}
                title={t("cabinet.slotTitle", { id: c.slot_id, status: label.text })}>
                <span className="cab-num">{c.slot_id}</span>
                <span className="cab-handle" />
                {slot?.package && <span className="cab-parcel" aria-label={t("cabinet.hasParcel")} />}
                <span className="cab-status">{mark ? t(`cabinet.mark.${mark}`) : label.text}</span>
              </button>
            );
          })}
          {cells.map(({ row, col }) => (
            <button key={`${row}:${col}`} type="button" className="cab-empty-cell"
              style={{ gridRow: row + 1, gridColumn: col + 1 }} onClick={() => onCellClick?.(row, col)}>+</button>
          ))}
        </div>
        {layout.control_column === "right" && control}
      </div>
      <div className="cab-feet"><i /><i /></div>
    </div>
  );
}
