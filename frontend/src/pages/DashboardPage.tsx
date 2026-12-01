import { useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import {
  AlertTriangle,
  ArrowUpRight,
  CalendarRange,
  CheckCircle2,
  ChevronRight,
  Filter,
  Play,
  Radar,
  RefreshCcw,
  Server as ServerIcon,
  ShieldAlert,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StartAuditModal } from "../components/StartAuditModal";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  PageHeader,
  ScoreRing,
  SectionHeader,
  SeverityBadge,
} from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { useTheme } from "../context/ThemeContext";
import { dashboardApi, profilesApi, serversApi } from "../lib/api";
import {
  dateTime,
  environmentLabel,
  percent,
  relativeTime,
  runStatusLabel,
  shortDate,
} from "../lib/format";
import type { DashboardData } from "../types";

function periodDates(days: string): { from: string; to: string } {
  const to = new Date();
  const from = new Date();
  from.setDate(to.getDate() - Number(days));
  return { from: from.toISOString().slice(0, 10), to: to.toISOString().slice(0, 10) };
}

function metricTone(value: number | null) {
  if (value === null) return "text-slate-400";
  if (value >= 80) return "text-emerald-600 dark:text-emerald-400";
  if (value >= 60) return "text-amber-600 dark:text-amber-400";
  return "text-red-600 dark:text-red-400";
}

function ChartTooltip({ active, payload, label }: { active?: boolean; payload?: { value: number }[]; label?: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-xl border border-line bg-white px-3 py-2 shadow-lift dark:bg-ink-900">
      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{label}</p>
      <p className="mt-0.5 text-sm font-bold text-ink-900 dark:text-slate-100">{percent(payload[0]?.value)}</p>
    </div>
  );
}

export function DashboardPage() {
  const { hasPermission, user } = useAuth();
  const { isDark } = useTheme();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [days, setDays] = useState("30");
  const [serverId, setServerId] = useState("");
  const [profileId, setProfileId] = useState("");
  const [environment, setEnvironment] = useState("");
  const [severity, setSeverity] = useState("");
  const [auditOpen, setAuditOpen] = useState(false);
  const dates = useMemo(() => periodDates(days), [days]);

  const periods = [
    { value: "30", label: t("Últimos 30 días", "Last 30 days") },
    { value: "90", label: t("Últimos 90 días", "Last 90 days") },
    { value: "180", label: t("Últimos 180 días", "Last 180 days") },
    { value: "365", label: t("Último año", "Last year") },
  ];

  const dashboardQuery = useQuery({
    queryKey: ["dashboard", days, serverId, profileId, environment, severity],
    queryFn: () =>
      dashboardApi.get({
        date_from: dates.from,
        date_to: dates.to,
        server_id: serverId || undefined,
        profile_id: profileId || undefined,
        environment: environment || undefined,
        severity: severity || undefined,
      }),
  });
  const profilesQuery = useQuery({
    queryKey: ["profiles"],
    queryFn: profilesApi.list,
    enabled: hasPermission("profiles:read"),
  });
  const serversQuery = useQuery({
    queryKey: ["servers", "dashboard-filter"],
    queryFn: () => serversApi.list({ page_size: 200 }),
    enabled: hasPermission("servers:read"),
  });

  const data: DashboardData | undefined = dashboardQuery.data;
  const summary = data?.summary;
  const activeFilters = Boolean(serverId || profileId || environment || severity);

  return (
    <>
      <PageHeader
        kicker={t("Postura de seguridad", "Security posture")}
        title="Dashboard"
        description={
          <>
            {t(
              "Visión consolidada de cumplimiento, hallazgos y actividad de auditoría de ",
              "Consolidated overview of compliance, findings, and audit activity for ",
            )}
            <span className="font-semibold text-slate-700 dark:text-slate-200">{user?.organization_name}</span>.
          </>
        }
        actions={
          <>
            <Button
              variant="secondary"
              icon={<RefreshCcw className={clsx("h-4 w-4", dashboardQuery.isFetching && "animate-spin")} />}
              onClick={() => void dashboardQuery.refetch()}
            >
              {t("Actualizar", "Refresh")}
            </Button>
            {hasPermission("audits:execute") && (
              <Button icon={<Play className="h-4 w-4" />} onClick={() => setAuditOpen(true)}>
                {t("Nueva auditoría", "New audit")}
              </Button>
            )}
          </>
        }
      />

      <Card className="mb-5 p-3">
        <div className="flex flex-col gap-2.5 lg:flex-row lg:items-center">
          <div className="flex items-center gap-2 px-1 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">
            <Filter className="h-3.5 w-3.5" />
            {t("Filtros", "Filters")}
          </div>
          <div className="grid flex-1 gap-2 sm:grid-cols-2 lg:grid-cols-5">
            <select className="select py-2 text-xs" value={days} onChange={(event) => setDays(event.target.value)} aria-label={t("Periodo", "Period")}>
              {periods.map((period) => (
                <option key={period.value} value={period.value}>
                  {period.label}
                </option>
              ))}
            </select>
            <select className="select py-2 text-xs" value={serverId} onChange={(event) => setServerId(event.target.value)} aria-label={t("Servidor", "Server")}>
              <option value="">{t("Todos los servidores", "All servers")}</option>
              {(serversQuery.data?.items ?? []).map((server) => (
                <option key={server.id} value={server.id}>
                  {server.name}
                </option>
              ))}
            </select>
            <select className="select py-2 text-xs" value={profileId} onChange={(event) => setProfileId(event.target.value)} aria-label={t("Perfil", "Profile")}>
              <option value="">{t("Todos los perfiles", "All profiles")}</option>
              {(profilesQuery.data ?? []).map((profile) => (
                <option key={profile.id} value={profile.id}>
                  {profile.name}
                </option>
              ))}
            </select>
            <select className="select py-2 text-xs" value={environment} onChange={(event) => setEnvironment(event.target.value)} aria-label={t("Entorno", "Environment")}>
              <option value="">{t("Todos los entornos", "All environments")}</option>
              <option value="production">{t("Producción", "Production")}</option>
              <option value="staging">{t("Pruebas", "Staging")}</option>
              <option value="development">{t("Desarrollo", "Development")}</option>
            </select>
            <select className="select py-2 text-xs" value={severity} onChange={(event) => setSeverity(event.target.value)} aria-label={t("Severidad", "Severity")}>
              <option value="">{t("Todas las severidades", "All severities")}</option>
              <option value="critical">{t("Crítica", "Critical")}</option>
              <option value="high">{t("Alta", "High")}</option>
              <option value="medium">{t("Media", "Medium")}</option>
              <option value="low">{t("Baja", "Low")}</option>
            </select>
          </div>
          {activeFilters && (
            <button
              className="px-2 text-[11px] font-semibold text-accent-700 hover:underline dark:text-accent-400"
              onClick={() => {
                setServerId("");
                setProfileId("");
                setEnvironment("");
                setSeverity("");
              }}
            >
              {t("Limpiar", "Clear")}
            </button>
          )}
        </div>
      </Card>

      {dashboardQuery.isLoading ? (
        <div className="grid gap-5 lg:grid-cols-12">
          <div className="skeleton h-64 lg:col-span-7" />
          <div className="skeleton h-64 lg:col-span-5" />
          <div className="skeleton h-80 lg:col-span-8" />
          <div className="skeleton h-80 lg:col-span-4" />
        </div>
      ) : dashboardQuery.isError ? (
        <ErrorState
          message={t(
            "No se pudieron obtener los indicadores desde PostgreSQL.",
            "Could not retrieve dashboard metrics from PostgreSQL.",
          )}
          onRetry={() => void dashboardQuery.refetch()}
        />
      ) : summary ? (
        <>
          <div className="grid gap-5 lg:grid-cols-12">
            <Card className="relative overflow-hidden p-6 lg:col-span-7">
              <div className="pointer-events-none absolute -right-16 -top-24 h-72 w-72 rounded-full bg-cyan-100/50 blur-2xl dark:bg-cyan-500/10" />
              <div className="relative flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="section-kicker">{t("Cumplimiento actual", "Current compliance")}</p>
                  <h2 className="mt-1 text-xl font-bold text-ink-950 dark:text-white">{t("Postura de hardening", "Hardening posture")}</h2>
                  <p className="mt-1.5 max-w-sm text-xs leading-5 text-slate-500 dark:text-slate-400">
                    {t(
                      "Última evaluación disponible por servidor en el periodo. La cobertura indica qué porcentaje de controles pudo evaluarse.",
                      "Latest available assessment per server in the period. Coverage indicates the percentage of controls evaluated.",
                    )}
                  </p>
                  <div className="mt-5 grid grid-cols-3 gap-4">
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("Auditados", "Audited")}</p>
                      <p className="mt-1 text-lg font-bold text-emerald-600 dark:text-emerald-400">{summary.audited_servers}</p>
                      <p className="text-[10px] text-slate-400">{t("servidores", "servers")}</p>
                    </div>
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("Cobertura", "Coverage")}</p>
                      <p className="mt-1 text-lg font-bold text-ink-900 dark:text-slate-100">{percent(summary.evaluation_coverage)}</p>
                      <p className="text-[10px] text-slate-400">{t("controles evaluados", "controls evaluated")}</p>
                    </div>
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("Hallazgos", "Findings")}</p>
                      <p className="mt-1 text-lg font-bold text-ink-900 dark:text-slate-100">
                        {summary.findings_critical + summary.findings_high + summary.findings_medium + summary.findings_low}
                      </p>
                      <p className="text-[10px] text-slate-400">{t("activos", "active")}</p>
                    </div>
                  </div>
                </div>
                <ScoreRing score={summary.average_score} size={156} strokeWidth={10} />
              </div>
              <div className="relative mt-6 flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-line pt-4 text-[11px] text-slate-500 dark:text-slate-400">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> {t("Score = aprobados / aplicables evaluados", "Score = passed / evaluated applicable")}
                </span>
                <span>{t("No aplicables y no evaluados se excluyen del denominador.", "Not applicable and not evaluated are excluded from the denominator.")}</span>
              </div>
            </Card>

            <div className="grid gap-3 sm:grid-cols-2 lg:col-span-5">
              <Card className="p-4">
                <div className="flex items-start justify-between">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-100 text-slate-500 dark:bg-ink-800 dark:text-slate-300">
                    <ServerIcon className="h-4 w-4" />
                  </span>
                  <Link to="/servers" className="text-slate-300 hover:text-accent-600 dark:text-slate-600 dark:hover:text-accent-400" aria-label={t("Ver servidores", "View servers")}>
                    <ArrowUpRight className="h-4 w-4" />
                  </Link>
                </div>
                <p className="mt-4 text-2xl font-bold tabular-nums text-ink-950 dark:text-white">{summary.total_servers}</p>
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{t("Servidores registrados", "Registered servers")}</p>
                <p className="mt-2 text-[10px] text-slate-400">
                  {summary.audited_servers} {t("auditados", "audited")} · {summary.pending_servers} {t("pendientes", "pending")}
                </p>
              </Card>
              <Card className="p-4">
                <div className="flex items-start justify-between">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-50 text-accent-700 dark:bg-cyan-950/60 dark:text-accent-400">
                    <Radar className="h-4 w-4" />
                  </span>
                  <Link to="/audits" className="text-slate-300 hover:text-accent-600 dark:text-slate-600 dark:hover:text-accent-400" aria-label={t("Ver auditorías", "View audits")}>
                    <ArrowUpRight className="h-4 w-4" />
                  </Link>
                </div>
                <p className="mt-4 text-2xl font-bold tabular-nums text-ink-950 dark:text-white">{summary.audits_in_period}</p>
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{t("Auditorías en el periodo", "Audits in period")}</p>
                <p className="mt-2 text-[10px] text-slate-400">
                  {t("Última", "Latest")}: {summary.last_audit_at ? relativeTime(summary.last_audit_at) : t("sin ejecuciones", "no runs yet")}
                </p>
              </Card>
              <Card className="p-4">
                <div className="flex items-start justify-between">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-red-50 text-red-600 dark:bg-red-950/60 dark:text-red-400">
                    <ShieldAlert className="h-4 w-4" />
                  </span>
                  <Link to="/findings?severity=critical" className="text-slate-300 hover:text-accent-600 dark:text-slate-600 dark:hover:text-accent-400" aria-label={t("Ver hallazgos", "View findings")}>
                    <ArrowUpRight className="h-4 w-4" />
                  </Link>
                </div>
                <p className="mt-4 text-2xl font-bold tabular-nums text-ink-950 dark:text-white">
                  {summary.findings_critical + summary.findings_high}
                </p>
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{t("Hallazgos críticos y altos", "Critical & high findings")}</p>
                <div className="mt-2 flex gap-2 text-[10px]">
                  <span className="text-red-600 dark:text-red-400">{summary.findings_critical} {t("críticos", "critical")}</span>
                  <span className="text-orange-600 dark:text-orange-400">{summary.findings_high} {t("altos", "high")}</span>
                </div>
              </Card>
              <Card className="p-4">
                <div className="flex items-start justify-between">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-50 text-violet-600 dark:bg-violet-950/60 dark:text-violet-400">
                    <Sparkles className="h-4 w-4" />
                  </span>
                  <Link to="/recommendations?status=pending_review" className="text-slate-300 hover:text-accent-600 dark:text-slate-600 dark:hover:text-accent-400" aria-label={t("Ver recomendaciones", "View recommendations")}>
                    <ArrowUpRight className="h-4 w-4" />
                  </Link>
                </div>
                <p className="mt-4 text-2xl font-bold tabular-nums text-ink-950 dark:text-white">{summary.pending_recommendations}</p>
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{t("Recomendaciones por revisar", "Pending recommendations")}</p>
                <p className="mt-2 text-[10px] text-slate-400">{t("Ningún comando se ejecuta automáticamente", "No command runs automatically")}</p>
              </Card>
            </div>
          </div>

          <div className="mt-5 grid gap-5 lg:grid-cols-12">
            <Card className="p-5 lg:col-span-8">
              <SectionHeader
                title={t("Evolución del cumplimiento", "Compliance trend")}
                description={t("Promedio semanal de auditorías completadas.", "Weekly average of completed audits.")}
                action={
                  data?.trend.length ? (
                    <Badge tone="neutral" dot>
                      {data.trend.length} {t("semanas", "weeks")}
                    </Badge>
                  ) : undefined
                }
              />
              <div className="mt-5 h-[260px]">
                {data && data.trend.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data.trend} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                      <defs>
                        <linearGradient id="scoreFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#06b6d4" stopOpacity={0.28} />
                          <stop offset="100%" stopColor="#06b6d4" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid stroke={isDark ? "#1e293b" : "#eef2f7"} strokeDasharray="3 3" vertical={false} />
                      <XAxis
                        dataKey="period"
                        tickFormatter={(value: string) => shortDate(value)}
                        tick={{ fontSize: 10, fill: "#94a3b8" }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <YAxis
                        domain={[0, 100]}
                        tickFormatter={(value: number) => `${value}%`}
                        tick={{ fontSize: 10, fill: "#94a3b8" }}
                        axisLine={false}
                        tickLine={false}
                        width={46}
                      />
                      <Tooltip content={<ChartTooltip />} cursor={{ stroke: isDark ? "#334155" : "#cbd5e1", strokeDasharray: "3 3" }} />
                      <Area
                        type="monotone"
                        dataKey="average_score"
                        stroke={isDark ? "#22d3ee" : "#0891b2"}
                        strokeWidth={2.5}
                        fill="url(#scoreFill)"
                        dot={{ r: 3, fill: isDark ? "#0b1220" : "#fff", stroke: isDark ? "#22d3ee" : "#0891b2", strokeWidth: 2 }}
                        activeDot={{ r: 5 }}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <EmptyState
                    icon={<CalendarRange className="h-5 w-5" />}
                    title={t("Aún no hay tendencia", "No trend data yet")}
                    description={t(
                      "Ejecute auditorías en este periodo para visualizar la evolución del cumplimiento.",
                      "Run audits in this period to visualize compliance trends.",
                    )}
                    className="h-full py-6"
                  />
                )}
              </div>
            </Card>

            <Card className="p-5 lg:col-span-4">
              <SectionHeader
                title={t("Hallazgos por severidad", "Findings by severity")}
                description={t("Incumplimientos activos.", "Active non-compliant checks.")}
              />
              <div className="mt-5 space-y-4">
                {[
                  { key: "critical", label: t("Crítica", "Critical"), value: summary.findings_critical, color: "bg-red-500" },
                  { key: "high", label: t("Alta", "High"), value: summary.findings_high, color: "bg-orange-500" },
                  { key: "medium", label: t("Media", "Medium"), value: summary.findings_medium, color: "bg-amber-500" },
                  { key: "low", label: t("Baja", "Low"), value: summary.findings_low, color: "bg-blue-500" },
                ].map((item) => {
                  const total =
                    summary.findings_critical +
                    summary.findings_high +
                    summary.findings_medium +
                    summary.findings_low +
                    summary.findings_info;
                  const width = total ? Math.max(4, (item.value / total) * 100) : 0;
                  return (
                    <Link key={item.key} to={`/findings?severity=${item.key}`} className="block group">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-medium text-slate-600 group-hover:text-ink-900 dark:text-slate-300 dark:group-hover:text-white">{item.label}</span>
                        <span className="font-bold tabular-nums text-ink-900 dark:text-slate-100">{item.value}</span>
                      </div>
                      <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div className={`h-full rounded-full ${item.color} transition-all`} style={{ width: `${width}%` }} />
                      </div>
                    </Link>
                  );
                })}
              </div>
              <div className="mt-5 rounded-xl border border-dashed border-line bg-slate-50/60 p-3 dark:bg-ink-800/50">
                <p className="text-[10px] leading-4 text-slate-500 dark:text-slate-400">
                  {t(
                    "Los conteos se actualizan con los hallazgos activos. Un hallazgo resuelto permanece en el histórico del servidor.",
                    "Counts reflect active findings. Resolved findings remain in the server history.",
                  )}
                </p>
              </div>
            </Card>
          </div>

          <div className="mt-5 grid gap-5 lg:grid-cols-12">
            <Card className="overflow-hidden lg:col-span-7">
              <div className="p-5 pb-2">
                <SectionHeader
                  title={t("Controles que fallan con más frecuencia", "Most frequently failing controls")}
                  description={t("Frecuencia de incumplimiento en el periodo seleccionado.", "Failure frequency in the selected period.")}
                />
              </div>
              {data.top_failures.length ? (
                <div className="divide-y divide-line/70">
                  {data.top_failures.map((failure, index) => (
                    <div key={failure.control_id} className="flex items-center gap-3 px-5 py-3.5">
                      <span className="w-4 text-[11px] font-bold tabular-nums text-slate-300 dark:text-slate-600">{String(index + 1).padStart(2, "0")}</span>
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <p className="truncate text-xs font-semibold text-ink-900 dark:text-slate-100">{failure.title}</p>
                          <Badge tone="neutral">{failure.cis_reference ?? t("Interno", "Internal")}</Badge>
                        </div>
                        <div className="mt-1 flex items-center gap-3">
                          <SeverityBadge severity={failure.severity} />
                          <span className="text-[10px] text-slate-400">
                            {failure.affected_servers} {t("servidor(es)", "server(s)")}
                          </span>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-bold tabular-nums text-ink-900 dark:text-slate-100">{failure.failure_count}</p>
                        <p className="text-[9px] uppercase tracking-wider text-slate-400">{t("fallos", "failures")}</p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={<CheckCircle2 className="h-5 w-5" />}
                  title={t("Sin fallos registrados", "No failures recorded")}
                  description={t("No hay controles incumplidos en el periodo y filtros actuales.", "No failing controls in the current period and filters.")}
                />
              )}
            </Card>

            <Card className="overflow-hidden lg:col-span-5">
              <div className="p-5 pb-2">
                <SectionHeader
                  title={t("Servidores con mayor riesgo", "Highest-risk servers")}
                  description={t("Ordenado por hallazgos críticos, altos y score.", "Ranked by critical/high findings and score.")}
                />
              </div>
              {data.riskiest_servers.length ? (
                <div className="divide-y divide-line/70">
                  {data.riskiest_servers.map((server) => (
                    <button
                      key={server.id}
                      onClick={() => navigate(`/servers/${server.id}`)}
                      className="flex w-full items-center gap-3 px-5 py-3.5 text-left transition hover:bg-slate-50 dark:hover:bg-white/[0.03]"
                    >
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-ink-900 text-[10px] font-bold text-cyan-300 dark:bg-ink-800 dark:ring-1 dark:ring-white/10">
                        {server.name.slice(0, 2).toUpperCase()}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-xs font-semibold text-ink-900 dark:text-slate-100">{server.name}</p>
                        <p className="truncate text-[10px] text-slate-400">
                          {server.hostname} · {environmentLabel[server.environment]}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className={clsx("text-sm font-bold tabular-nums", metricTone(server.score))}>
                          {percent(server.score)}
                        </p>
                        <p className="text-[9px] text-red-500 dark:text-red-400">
                          {server.critical_findings + server.high_findings} {t("graves", "severe")}
                        </p>
                      </div>
                      <ChevronRight className="h-4 w-4 text-slate-300 dark:text-slate-600" />
                    </button>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={<ServerIcon className="h-5 w-5" />}
                  title={t("Sin servidores evaluados", "No evaluated servers")}
                  description={t("Registre y audite servidores para priorizar riesgos.", "Register and audit servers to prioritize risks.")}
                />
              )}
            </Card>
          </div>

          <Card className="mt-5 overflow-hidden">
            <div className="flex items-center justify-between gap-4 p-5 pb-2">
              <SectionHeader
                title={t("Actividad reciente", "Recent activity")}
                description={t("Últimas ejecuciones registradas.", "Latest recorded runs.")}
              />
              <Link to="/audits" className="text-[11px] font-semibold text-accent-700 hover:underline dark:text-accent-400">
                {t("Ver todas", "View all")}
              </Link>
            </div>
            {data.recent_runs.length ? (
              <div className="overflow-x-auto">
                <table className="data-table min-w-[760px]">
                  <thead>
                    <tr>
                      <th>{t("Servidor", "Server")}</th>
                      <th>{t("Estado", "Status")}</th>
                      <th>{t("Cumplimiento", "Compliance")}</th>
                      <th>{t("Incumplidos", "Failed")}</th>
                      <th>{t("Fecha", "Date")}</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_runs.map((run) => (
                      <tr
                        key={run.id}
                        className="clickable"
                        onClick={() => navigate(`/audits/${run.id}`)}
                      >
                        <td>
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-ink-900 dark:text-slate-100">{run.server_name}</span>
                            {run.is_simulated && <Badge tone="warning">{t("Simulado", "Simulated")}</Badge>}
                          </div>
                        </td>
                        <td>
                          <Badge
                            tone={
                              run.status === "completed"
                                ? "success"
                                : run.status === "failed"
                                  ? "danger"
                                  : "info"
                            }
                          >
                            {runStatusLabel[run.status]}
                          </Badge>
                        </td>
                        <td>
                          <span className={clsx("font-bold tabular-nums", metricTone(run.score))}>
                            {percent(run.score)}
                          </span>
                        </td>
                        <td>
                          <span className="inline-flex items-center gap-1 text-xs">
                            <XCircle className="h-3.5 w-3.5 text-red-500" />
                            {run.failed_count}
                          </span>
                        </td>
                        <td className="whitespace-nowrap text-xs text-slate-500 dark:text-slate-400">{dateTime(run.created_at)}</td>
                        <td>
                          <ChevronRight className="h-4 w-4 text-slate-300 dark:text-slate-600" />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <EmptyState
                icon={<Radar className="h-5 w-5" />}
                title={t("Sin auditorías en el periodo", "No audits in this period")}
                description={t("Inicie una auditoría para comenzar a construir el histórico de seguridad.", "Start an audit to begin building your security history.")}
                action={
                  hasPermission("audits:execute") ? (
                    <Button icon={<Play className="h-4 w-4" />} onClick={() => setAuditOpen(true)}>
                      {t("Nueva auditoría", "New audit")}
                    </Button>
                  ) : undefined
                }
              />
            )}
          </Card>

          {summary.total_servers === 0 && (
            <Card className="mt-5 border-dashed p-6">
              <div className="flex flex-col items-start gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-start gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-50 text-accent-700 dark:bg-cyan-950/60 dark:text-accent-400">
                    <AlertTriangle className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="text-sm font-bold text-ink-900 dark:text-slate-100">{t("La plataforma está lista", "Platform is ready")}</p>
                    <p className="mt-1 text-xs leading-5 text-slate-500 dark:text-slate-400">
                      {t(
                        "Registre el primer servidor y confirme la autorización explícita para auditarlo.",
                        "Register your first server and confirm explicit authorization to audit it.",
                      )}
                    </p>
                  </div>
                </div>
                <Link to="/servers">
                  <Button variant="secondary" icon={<ArrowUpRight className="h-4 w-4" />}>
                    {t("Ir a servidores", "Go to servers")}
                  </Button>
                </Link>
              </div>
            </Card>
          )}
        </>
      ) : (
        <ErrorState />
      )}
      <StartAuditModal open={auditOpen} onClose={() => setAuditOpen(false)} />
    </>
  );
}
