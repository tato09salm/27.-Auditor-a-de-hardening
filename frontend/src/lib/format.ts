import { getActiveLanguage } from "../context/LanguageContext";
import type { FindingStatus, RunStatus, Severity } from "../types";

const severityLabelsEs: Record<Severity, string> = {
  critical: "Crítica",
  high: "Alta",
  medium: "Media",
  low: "Baja",
  info: "Informativa",
};

const severityLabelsEn: Record<Severity, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
  info: "Info",
};

function createLocalizedMap<T extends Record<string, string>>(es: T, en: T): T {
  return new Proxy(es, {
    get(_target, prop: string) {
      const dict = getActiveLanguage() === "en" ? en : es;
      return dict[prop];
    },
    ownKeys() {
      return Reflect.ownKeys(es);
    },
    getOwnPropertyDescriptor(_target, prop) {
      const dict = getActiveLanguage() === "en" ? en : es;
      return Object.getOwnPropertyDescriptor(dict, prop);
    },
  });
}

export const severityLabel: Record<Severity, string> = createLocalizedMap(
  severityLabelsEs,
  severityLabelsEn,
);

export const severityOrder: Severity[] = ["critical", "high", "medium", "low", "info"];

const findingStatusLabelsEs: Record<FindingStatus, string> = {
  detected: "Detectado",
  in_review: "En revisión",
  correction_planned: "Corrección planificada",
  fixed_pending_validation: "Corregido pendiente de validación",
  resolved: "Resuelto",
  risk_accepted: "Riesgo aceptado",
  false_positive: "Falso positivo",
};

const findingStatusLabelsEn: Record<FindingStatus, string> = {
  detected: "Detected",
  in_review: "In review",
  correction_planned: "Fix planned",
  fixed_pending_validation: "Fixed pending validation",
  resolved: "Resolved",
  risk_accepted: "Risk accepted",
  false_positive: "False positive",
};

export const findingStatusLabel: Record<FindingStatus, string> = createLocalizedMap(
  findingStatusLabelsEs,
  findingStatusLabelsEn,
);

const runStatusLabelsEs: Record<RunStatus, string> = {
  queued: "En cola",
  running: "Ejecutando",
  completed: "Completada",
  failed: "Fallida",
  cancelled: "Cancelada",
};

const runStatusLabelsEn: Record<RunStatus, string> = {
  queued: "Queued",
  running: "Running",
  completed: "Completed",
  failed: "Failed",
  cancelled: "Cancelled",
};

export const runStatusLabel: Record<RunStatus, string> = createLocalizedMap(
  runStatusLabelsEs,
  runStatusLabelsEn,
);

const statusLabelsEs: Record<string, string> = {
  passed: "Aprobado",
  failed: "Incumplido",
  not_applicable: "No aplica",
  not_evaluated: "No evaluado",
  online: "En línea",
  offline: "Sin conexión",
  pending: "Pendiente",
  auth_error: "Error de autenticación",
  disabled: "Desactivado",
  pending_review: "Pendiente de revisión",
  approved: "Aprobada",
  rejected: "Rechazada",
  superseded: "Reemplazada",
  invalid: "Inválida",
  success: "Éxito",
  failure: "Fallo",
  denied: "Denegado",
  technical: "Técnico",
  executive: "Ejecutivo",
  low_risk: "Bajo",
};

const statusLabelsEn: Record<string, string> = {
  passed: "Passed",
  failed: "Failed",
  not_applicable: "Not applicable",
  not_evaluated: "Not evaluated",
  online: "Online",
  offline: "Offline",
  pending: "Pending",
  auth_error: "Auth error",
  disabled: "Disabled",
  pending_review: "Pending review",
  approved: "Approved",
  rejected: "Rejected",
  superseded: "Superseded",
  invalid: "Invalid",
  success: "Success",
  failure: "Failure",
  denied: "Denied",
  technical: "Technical",
  executive: "Executive",
  low_risk: "Low",
};

export const statusLabel: Record<string, string> = createLocalizedMap(
  statusLabelsEs,
  statusLabelsEn,
);

const environmentLabelsEs: Record<string, string> = {
  development: "Desarrollo",
  staging: "Pruebas",
  production: "Producción",
};

const environmentLabelsEn: Record<string, string> = {
  development: "Development",
  staging: "Staging",
  production: "Production",
};

export const environmentLabel: Record<string, string> = createLocalizedMap(
  environmentLabelsEs,
  environmentLabelsEn,
);

function currentLocale(): string {
  return getActiveLanguage() === "en" ? "en-US" : "es-PE";
}

export function dateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat(currentLocale(), {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function shortDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat(currentLocale(), { dateStyle: "medium" }).format(date);
}

export function relativeTime(value: string | null | undefined): string {
  const isEn = getActiveLanguage() === "en";
  if (!value) return isEn ? "no data" : "sin datos";
  const date = new Date(value).getTime();
  const diff = Date.now() - date;
  const minutes = Math.round(diff / 60000);
  if (Math.abs(minutes) < 1) return isEn ? "just now" : "hace instantes";
  if (Math.abs(minutes) < 60) return isEn ? `${minutes}m ago` : `hace ${minutes} min`;
  const hours = Math.round(minutes / 60);
  if (Math.abs(hours) < 24) return isEn ? `${hours}h ago` : `hace ${hours} h`;
  const days = Math.round(hours / 24);
  if (Math.abs(days) < 30) return isEn ? `${days}d ago` : `hace ${days} d`;
  return shortDate(value);
}

export function percent(value: number | null | undefined, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return `${value.toFixed(decimals)}%`;
}

export function number(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat(currentLocale()).format(value);
}

export function bytes(value: number): string {
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / (1024 * 1024)).toFixed(1)} MB`;
}

export function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}

export function scoreTone(score: number | null | undefined): "good" | "warn" | "bad" | "empty" {
  if (score === null || score === undefined) return "empty";
  if (score >= 80) return "good";
  if (score >= 60) return "warn";
  return "bad";
}

export function truncate(value: string, length = 120): string {
  if (value.length <= length) return value;
  return `${value.slice(0, length)}…`;
}

export function prettyJson(value: unknown): string {
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}
