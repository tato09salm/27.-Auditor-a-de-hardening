import clsx from "clsx";
import { Languages } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";

export function LanguageToggle({
  compact = false,
  className,
}: {
  compact?: boolean;
  className?: string;
}) {
  const { lang, toggleLang, t } = useLanguage();
  const label = t("Cambiar idioma a inglés", "Switch language to Spanish");

  if (compact) {
    return (
      <button
        type="button"
        onClick={toggleLang}
        className={clsx(
          "inline-flex h-9 items-center gap-1 rounded-xl border border-line bg-white px-2.5 text-[11px] font-bold uppercase tracking-wider text-slate-600 shadow-sm transition hover:border-slate-300 hover:bg-slate-50 hover:text-ink-900 dark:bg-ink-800 dark:text-slate-200 dark:hover:border-slate-600 dark:hover:bg-ink-700 dark:hover:text-white",
          className,
        )}
        aria-label={label}
        title={label}
      >
        <Languages className="h-3.5 w-3.5 text-accent-600 dark:text-accent-400" />
        <span>{lang.toUpperCase()}</span>
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={toggleLang}
      className={clsx(
        "inline-flex h-9 items-center gap-1.5 rounded-xl border border-line bg-white px-3 text-xs font-semibold text-slate-600 shadow-sm transition hover:border-slate-300 hover:bg-slate-50 hover:text-ink-900 dark:bg-ink-800 dark:text-slate-200 dark:hover:border-slate-600 dark:hover:bg-ink-700 dark:hover:text-white",
        className,
      )}
      aria-label={label}
      title={label}
    >
      <Languages className="h-4 w-4 text-accent-600 dark:text-accent-400" />
      <span className="font-bold tracking-wide">{lang === "es" ? "ES" : "EN"}</span>
      <span className="hidden text-[10px] font-normal text-slate-400 sm:inline">
        / {lang === "es" ? "EN" : "ES"}
      </span>
    </button>
  );
}
