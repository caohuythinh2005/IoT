/** Shipments deposited from this browser that are still waiting to be collected.
 *  The backend does not record who made a shipment, so the browser remembers its own. */
export interface Watched { id: string; user: string; since: number }

const KEY = "smart-locker.watchedShipments";
const MAX_AGE_MS = 7 * 24 * 3600 * 1000;

const listeners = new Set<() => void>();
let raw: string | null = null;
let cache: Watched[] = [];

function parse(text: string | null): Watched[] {
  try {
    const value: unknown = JSON.parse(text ?? "[]");
    return Array.isArray(value)
      ? value.filter((w): w is Watched => typeof w?.id === "string" && typeof w?.user === "string") : [];
  } catch { return []; }
}

/** Returns the same array until the stored text changes, as useSyncExternalStore requires. */
export function getWatched(): Watched[] {
  let next: string | null = null;
  try { next = localStorage.getItem(KEY); } catch { /* storage unavailable */ }
  if (next !== raw) { raw = next; cache = parse(next); }
  return cache;
}

function save(list: Watched[]): void {
  try { localStorage.setItem(KEY, JSON.stringify(list)); } catch { /* storage unavailable */ }
  listeners.forEach((notify) => notify());
}

export function watchShipment(id: string, user: string): void {
  const now = Date.now();
  save([...getWatched().filter((w) => w.id !== id && now - w.since < MAX_AGE_MS), { id, user, since: now }]);
}

export function unwatchShipment(id: string): void {
  save(getWatched().filter((w) => w.id !== id));
}

/** Also follows changes made by other tabs of this browser. */
export function subscribeWatched(notify: () => void): () => void {
  listeners.add(notify);
  window.addEventListener("storage", notify);
  return () => {
    listeners.delete(notify);
    window.removeEventListener("storage", notify);
  };
}

/** Browsers only show the permission prompt in response to a click, so call this from one. */
export function askNotificationPermission(): void {
  if ("Notification" in window && Notification.permission === "default") void Notification.requestPermission();
}

export function showNotification(title: string, body: string, tag: string): void {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  try { new Notification(title, { body, tag }); } catch { /* some mobile browsers refuse; the in-page notice remains */ }
}
