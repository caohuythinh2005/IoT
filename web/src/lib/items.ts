import type { Messages } from "../i18n";
import type { ItemSize } from "./cabinet";

export type ItemId = keyof Messages["items"];

export interface ParcelPreset {
  /** Key under `items.*` in the i18n dictionaries. */
  id: ItemId;
  size: ItemSize;
}

const p = (id: ItemId, l: number, w: number, h: number): ParcelPreset =>
  ({ id, size: { length_mm: l, width_mm: w, height_mm: h } });

/** Common parcel shapes the shipper can pick instead of typing the size. */
export const PARCEL_PRESETS: ParcelPreset[] = [
  p("envelope", 320, 230, 15),
  p("boxS", 200, 150, 100),
  p("boxM", 300, 200, 150),
  p("boxL", 350, 180, 340),
  p("shoebox", 330, 200, 120),
  p("clothes", 350, 250, 80),
];
