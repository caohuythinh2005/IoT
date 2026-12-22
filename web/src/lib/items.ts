import type { Messages } from "../i18n";
import type { ItemSize } from "./cabinet";

export type ItemId = keyof Messages["items"];

export interface ItemKind {
  /** Key under `items.*` in the i18n dictionaries. */
  id: ItemId;
  size: ItemSize;
  /** False for things a locker must not accept (people, animals, vehicles…). */
  allowed: boolean;
}

const k = (id: ItemId, l: number, w: number, h: number, allowed = true): ItemKind =>
  ({ id, size: { length_mm: l, width_mm: w, height_mm: h }, allowed });

/** Typical packed size for each COCO-SSD class the camera may recognise. A photo alone
 *  cannot give real dimensions, so these are starting values the shipper confirms. */
export const COCO_ITEMS: Partial<Record<string, ItemKind>> = {
  backpack: k("backpack", 300, 180, 450),
  handbag: k("handbag", 300, 120, 250),
  suitcase: k("suitcase", 450, 250, 650),
  umbrella: k("umbrella", 300, 60, 60),
  tie: k("tie", 160, 100, 30),
  frisbee: k("frisbee", 270, 270, 30),
  "sports ball": k("sports ball", 230, 230, 230),
  "baseball glove": k("baseball glove", 300, 250, 120),
  "tennis racket": k("tennis racket", 690, 280, 40),
  skateboard: k("skateboard", 800, 210, 110),
  bottle: k("bottle", 80, 80, 270),
  "wine glass": k("wine glass", 100, 100, 220),
  cup: k("cup", 100, 100, 120),
  bowl: k("bowl", 180, 180, 90),
  banana: k("banana", 250, 150, 80),
  apple: k("apple", 200, 150, 100),
  orange: k("orange", 200, 150, 100),
  sandwich: k("sandwich", 180, 130, 70),
  pizza: k("pizza", 330, 330, 50),
  donut: k("donut", 200, 200, 80),
  cake: k("cake", 250, 250, 150),
  "potted plant": k("potted plant", 200, 200, 300),
  laptop: k("laptop", 360, 250, 30),
  mouse: k("mouse", 130, 80, 50),
  remote: k("remote", 200, 60, 30),
  keyboard: k("keyboard", 450, 150, 40),
  "cell phone": k("cell phone", 180, 100, 60),
  book: k("book", 240, 170, 30),
  clock: k("clock", 250, 250, 60),
  vase: k("vase", 150, 150, 300),
  scissors: k("scissors", 210, 90, 20),
  "teddy bear": k("teddy bear", 300, 200, 350),
  "hair drier": k("hair drier", 250, 100, 250),
  toothbrush: k("toothbrush", 200, 30, 30),
  "tv": k("tv", 650, 150, 420),
  microwave: k("microwave", 450, 350, 280),
  toaster: k("toaster", 300, 200, 200),
  person: k("person", 0, 0, 0, false),
  cat: k("cat", 0, 0, 0, false),
  dog: k("dog", 0, 0, 0, false),
  bird: k("bird", 0, 0, 0, false),
};

/** Common parcel shapes the shipper can pick without the camera. */
export const PARCEL_PRESETS: ItemKind[] = [
  k("envelope", 320, 230, 15),
  k("boxS", 200, 150, 100),
  k("boxM", 300, 200, 150),
  k("boxL", 350, 180, 340),
  k("shoebox", 330, 200, 120),
  k("clothes", 350, 250, 80),
];
