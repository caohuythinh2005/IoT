import type { CabinetLayout, Compartment, LockerSlot } from "../api/types";

/** Outer size of an item in millimetres; `height_mm` is the vertical side when kept upright. */
export interface ItemSize {
  length_mm: number;
  width_mm: number;
  height_mm: number;
}

/** Space left on every side so a parcel slides in and the door closes. */
export const CLEARANCE_MM = 10;

export interface SlotFit {
  slot_id: number;
  fits: boolean;
  free: boolean;
  /** Item volume / compartment volume, 0..1 when it fits. */
  fill: number;
  volume_l: number;
}

export interface Recommendation {
  /** Smallest free compartment the item fits in, or null. */
  best: number | null;
  slots: SlotFit[];
  /** True when the item fits an existing compartment but all of those are busy. */
  allBusy: boolean;
}

const desc = (values: number[]) => [...values].sort((a, b) => b - a);

/** Whether the item fits the compartment, trying every orientation unless it must stay upright. */
export function fits(item: ItemSize, c: Compartment, upright: boolean): boolean {
  const room = (v: number) => v - CLEARANCE_MM;
  if (upright) {
    const [a, b] = desc([item.length_mm, item.width_mm]);
    const [x, y] = desc([c.width_mm, c.depth_mm]);
    return item.height_mm <= room(c.height_mm) && a <= room(x) && b <= room(y);
  }
  const it = desc([item.length_mm, item.width_mm, item.height_mm]);
  const box = desc([c.width_mm, c.height_mm, c.depth_mm]);
  return it.every((v, i) => v <= room(box[i]));
}

export const volumeLitres = (c: Compartment) => (c.width_mm * c.height_mm * c.depth_mm) / 1e6;

/** A compartment can take a new parcel only when the device reports it empty and closed
 *  and no active shipment holds it; the backend checks the same again before allocating. */
export function isFree(slot: LockerSlot | undefined, reserved: ReadonlySet<number>): boolean {
  return !!slot && slot.status === "EMPTY" && slot.door === "CLOSED" && !slot.package && !reserved.has(slot.slot_id);
}

/** Ranks every compartment for the item and picks the tightest free one, so large
 *  compartments stay available for large parcels. */
export function recommend(item: ItemSize, layout: CabinetLayout, lockers: LockerSlot[],
  reserved: ReadonlySet<number>, upright: boolean): Recommendation {
  const itemVolume = item.length_mm * item.width_mm * item.height_mm;
  const slots = layout.compartments.map<SlotFit>((c) => {
    const capacity = c.width_mm * c.height_mm * c.depth_mm;
    return {
      slot_id: c.slot_id,
      fits: fits(item, c, upright),
      free: isFree(lockers.find((l) => l.slot_id === c.slot_id), reserved),
      fill: Math.min(1, itemVolume / capacity),
      volume_l: capacity / 1e6,
    };
  });
  const candidates = slots.filter((s) => s.fits && s.free)
    .sort((a, b) => a.volume_l - b.volume_l || a.slot_id - b.slot_id);
  return {
    best: candidates[0]?.slot_id ?? null,
    slots,
    allBusy: candidates.length === 0 && slots.some((s) => s.fits),
  };
}

function grid(name: string, variant: string, rows: number, columns: number,
  inner: { width: number; height: number; depth: number }): CabinetLayout {
  return {
    name, variant, rows, columns, control_column: "right",
    compartments: Array.from({ length: rows * columns }, (_, i) => ({
      slot_id: i + 1, row: Math.floor(i / columns), col: i % columns, row_span: 1, col_span: 1,
      width_mm: inner.width, height_mm: inner.height, depth_mm: inner.depth,
    })),
  };
}

/** Built cabinets from hardware/variants/<variant>/params.json. The display name comes from
 *  `setup.presetNames.<variant>`; `name` is only the stored default. */
export const CABINET_PRESETS: CabinetLayout[] = [
  grid("Tủ 4 ngăn", "tu-4-ngan", 2, 2, { width: 195, height: 362.5, depth: 385 }),
  grid("Tủ demo 1 ngăn", "demo-mini-1-ngan", 1, 1, { width: 195, height: 390, depth: 390 }),
];

/** The firmware drives at most this many locks (LOCKER_COUNT). */
export const MAX_COMPARTMENTS = 4;

export const formatMm = (c: Pick<Compartment, "width_mm" | "height_mm" | "depth_mm">) =>
  `${c.width_mm}×${c.height_mm}×${c.depth_mm} mm`;
