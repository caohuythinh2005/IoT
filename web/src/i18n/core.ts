import config from "./languages.json";
import fallbackMessages from "./locales/vi.json";

/** Text keys are semantic ("nav.shipments"), never a sentence in another language.
 *  Each language is one JSON file in ./locales, registered in ./languages.json.
 *  The fallback file (vi.json) defines the set of keys; scripts/check-locales.mjs makes
 *  every other file match it. */
export type Messages = typeof fallbackMessages;

type Paths<T, Prefix extends string = ""> = {
  [K in keyof T & string]: T[K] extends string ? `${Prefix}${K}` : Paths<T[K], `${Prefix}${K}.`>
}[keyof T & string];
export type MessageKey = Paths<Messages>;
export type Params = Record<string, string | number>;

export interface Language { code: string; name: string; short: string; intl: string }
export type Locale = string;

export const LANGUAGES: readonly Language[] = config.languages;
const FALLBACK: Locale = config.fallback;
const STORAGE_KEY = "smart-locker.locale";

/** Other locale files are code-split and fetched only when the user picks them. */
const loaders = import.meta.glob<{ default: unknown }>(["./locales/*.json", "!./locales/vi.json"]);
const loaded = new Map<Locale, unknown>([[FALLBACK, fallbackMessages]]);

const known = (code: string | null | undefined): code is Locale => !!code && LANGUAGES.some((l) => l.code === code);

function preferredLocale(): Locale {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (known(saved)) return saved;
  } catch { /* storage unavailable */ }
  const browser = navigator.language?.toLowerCase().split("-")[0];
  return known(browser) ? browser : config.default;
}

/** The active locale also lives here, so code outside React (API client, serial port,
 *  date formatting) produces text in the same language as the components. */
let current: Locale = FALLBACK;

export const getLocale = (): Locale => current;

/** Fetches a locale file once; unknown or missing locales resolve to the fallback. */
export async function loadLocale(code: Locale): Promise<Locale> {
  if (!known(code)) return FALLBACK;
  if (!loaded.has(code)) {
    const load = loaders[`./locales/${code}.json`];
    if (!load) return FALLBACK;
    loaded.set(code, (await load()).default);
  }
  return code;
}

export async function setLocale(code: Locale): Promise<Locale> {
  current = await loadLocale(code);
  document.documentElement.lang = current;
  try { localStorage.setItem(STORAGE_KEY, current); } catch { /* storage unavailable */ }
  return current;
}

/** Loads the saved or browser language before the first render. */
export const initI18n = (): Promise<Locale> => setLocale(preferredLocale()).catch(() => FALLBACK);

function lookup(messages: unknown, key: string): string | undefined {
  let node = messages;
  for (const part of key.split(".")) {
    if (typeof node !== "object" || node === null) return undefined;
    node = (node as Record<string, unknown>)[part];
  }
  return typeof node === "string" ? node : undefined;
}

/** Translates a key; `{name}` placeholders are filled from `params`. A key missing in the
 *  active file falls back to the fallback file, then to the key itself, so gaps stay visible. */
export function translate(key: MessageKey, params?: Params, locale: Locale = current): string {
  const text = lookup(loaded.get(locale), key) ?? lookup(fallbackMessages, key) ?? key;
  return params ? text.replace(/\{(\w+)\}/g, (m, name: string) => (name in params ? String(params[name]) : m)) : text;
}

export const intlLocale = (): string => LANGUAGES.find((l) => l.code === current)?.intl ?? "vi-VN";
