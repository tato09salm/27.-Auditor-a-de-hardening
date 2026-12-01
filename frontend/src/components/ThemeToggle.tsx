import clsx from "clsx";
import { Moon, Sun } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";
import { useTheme } from "../context/ThemeContext";

export function ThemeToggle({
  compact = false,
  className,
}: {
  compact?: boolean;
  className?: string;
}) {
  const { isDark, toggleTheme } = useTheme();
  const { t } = useLanguage();
  const label = isDark
    ? t("Cambiar a fondo claro", "Switch to light mode")
    : t("Cambiar a fondo oscuro", "Switch to dark mode");

  if (compact) {
    return (
      <button
        type="button"
        onClick={toggleTheme}
        className={clsx("icon-btn", className)}
        aria-label={label}
        title={label}
      >
        {isDark ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={toggleTheme}
      className={clsx(
        "inline-flex h-9 items-center gap-2 rounded-xl border border-line bg-white px-3 text-xs font-semibold text-slate-600 shadow-sm transition hover:border-slate-300 hover:bg-slate-50 hover:text-ink-900 dark:bg-ink-800 dark:text-slate-200 dark:hover:border-slate-600 dark:hover:bg-ink-700 dark:hover:text-white",
        className,
      )}
      aria-label={label}
      title={label}
    >
      {isDark ? (
        <>
          <Sun className="h-4 w-4 text-amber-400" />
          <span className="hidden sm:inline">{t("Claro", "Light")}</span>
        </>
      ) : (
        <>
          <Moon className="h-4 w-4 text-slate-500" />
          <span className="hidden sm:inline">{t("Oscuro", "Dark")}</span>
        </>
      )}
    </button>
  );
}
