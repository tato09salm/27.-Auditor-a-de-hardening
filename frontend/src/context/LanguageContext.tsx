import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export type Language = "es" | "en";

interface LanguageContextValue {
  lang: Language;
  isEnglish: boolean;
  setLang: (lang: Language) => void;
  toggleLang: () => void;
  t: (es: string, en: string) => string;
}

const STORAGE_KEY = "cis-hardening-lang";

let activeLanguage: Language = "es";

function resolveInitialLanguage(): Language {
  if (typeof window === "undefined") return "es";
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored === "es" || stored === "en") {
      activeLanguage = stored;
      return stored;
    }
    const browserLang = window.navigator.language?.toLowerCase() ?? "";
    if (browserLang.startsWith("en")) {
      activeLanguage = "en";
      return "en";
    }
  } catch {
    // ignore storage errors
  }
  activeLanguage = "es";
  return "es";
}

export function getActiveLanguage(): Language {
  return activeLanguage;
}

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Language>(resolveInitialLanguage);

  activeLanguage = lang;

  useEffect(() => {
    activeLanguage = lang;
    document.documentElement.lang = lang;
    try {
      window.localStorage.setItem(STORAGE_KEY, lang);
    } catch {
      // ignore storage errors
    }
  }, [lang]);

  const setLang = useCallback((next: Language) => {
    activeLanguage = next;
    setLangState(next);
  }, []);

  const toggleLang = useCallback(() => {
    setLangState((current) => {
      const next: Language = current === "es" ? "en" : "es";
      activeLanguage = next;
      return next;
    });
  }, []);

  const t = useCallback((es: string, en: string) => (lang === "en" ? en : es), [lang]);

  const value = useMemo<LanguageContextValue>(
    () => ({
      lang,
      isEnglish: lang === "en",
      setLang,
      toggleLang,
      t,
    }),
    [lang, setLang, toggleLang, t],
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage(): LanguageContextValue {
  const value = useContext(LanguageContext);
  if (!value) throw new Error("useLanguage debe usarse dentro de LanguageProvider");
  return value;
}
