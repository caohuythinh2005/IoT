import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { getLocale, LANGUAGES, setLocale, translate, type Locale, type MessageKey, type Params } from "./core";

interface I18n {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: (key: MessageKey, params?: Params) => string;
}

const Ctx = createContext<I18n | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setState] = useState<Locale>(getLocale);
  // Keep showing the current language until the new file has loaded.
  const change = useCallback((next: Locale) => { void setLocale(next).then(setState); }, []);
  // `locale` in the deps makes every consumer re-render with the new language.
  const t = useCallback((key: MessageKey, params?: Params) => translate(key, params, locale), [locale]);
  const value = useMemo(() => ({ locale, setLocale: change, t }), [locale, change, t]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useI18n(): I18n {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useI18n must be used inside <I18nProvider>");
  return ctx;
}

/** Shorthand for components that only need `t`. */
export const useT = () => useI18n().t;

export function LanguageSwitch({ className = "" }: { className?: string }) {
  const { locale, setLocale: change, t } = useI18n();
  return (
    <div className={`lang-switch ${className}`} role="group" aria-label={t("common.language")}>
      {LANGUAGES.map((l) => (
        <button key={l.code} type="button" className={l.code === locale ? "active" : ""} title={l.name}
          aria-pressed={l.code === locale} onClick={() => change(l.code)}>{l.short}</button>
      ))}
    </div>
  );
}
