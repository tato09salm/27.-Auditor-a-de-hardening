import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { ChevronRight, ShieldAlert, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  Badge,
  EmptyState,
  ErrorState,
  PageHeader,
  Pagination,
  RecommendationStatusBadge,
  TableSkeleton,
} from "../components/ui";
import { useLanguage } from "../context/LanguageContext";
import { recommendationsApi } from "../lib/api";
import { relativeTime } from "../lib/format";

export function RecommendationsPage() {
  const { t } = useLanguage();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState(searchParams.get("status") ?? "");
  const [page, setPage] = useState(1);
  const findingId = searchParams.get("finding_id") ?? undefined;
  const statusFilters = [
    ["", t("Todas", "All")],
    ["pending_review", t("Por revisar", "Pending review")],
    ["approved", t("Aprobadas", "Approved")],
    ["rejected", t("Rechazadas", "Rejected")],
    ["superseded", t("Reemplazadas", "Superseded")],
  ] as const;
  const query = useQuery({
    queryKey: ["recommendations", "list", status, findingId, page],
    queryFn: () =>
      recommendationsApi.list({
        status: status || undefined,
        finding_id: findingId,
        page,
        page_size: 20,
      }),
    placeholderData: keepPreviousData,
  });

  return (
    <>
      <PageHeader
        kicker={t("Asistencia con revisión humana", "Human-reviewed assistance")}
        title={t("Recomendaciones IA", "AI Recommendations")}
        description={t(
          "Planes de corrección generados con LangChain y Ollama. Ningún comando se ejecuta desde la plataforma; toda propuesta requiere revisión y aprobación.",
          "Remediation plans generated with LangChain and Ollama. No command is executed by the platform; every proposal requires human review and approval.",
        )}
      />

      <div className="mb-5 flex flex-wrap items-center gap-1.5">
        {statusFilters.map(([value, label]) => (
          <button
            key={value}
            onClick={() => {
              setStatus(value);
              setPage(1);
            }}
            className={clsx(
              "rounded-full border px-3.5 py-1.5 text-[11px] font-semibold transition",
              status === value
                ? "border-ink-900 bg-ink-900 text-white dark:border-accent-500 dark:bg-accent-500 dark:text-ink-950"
                : "border-line bg-white dark:bg-ink-900 text-slate-500 hover:border-slate-300 dark:hover:border-slate-600 hover:text-slate-800 dark:hover:text-slate-200",
            )}
          >
            {label}
          </button>
        ))}
        {findingId && (
          <Link to="/recommendations" className="ml-auto text-[11px] font-semibold text-accent-700 dark:text-accent-400 hover:underline">
            {t("Quitar filtro de hallazgo", "Clear finding filter")}
          </Link>
        )}
      </div>

      {query.isLoading ? (
        <TableSkeleton rows={6} cols={6} />
      ) : query.isError ? (
        <ErrorState message={t("No se pudieron consultar las recomendaciones.", "Unable to load recommendations.")} onRetry={() => void query.refetch()} />
      ) : query.data?.items.length ? (
        <div className="table-shell">
          <div className="overflow-x-auto">
            <table className="data-table min-w-[960px]">
              <thead>
                <tr>
                  <th>{t("Propuesta", "Proposal")}</th>
                  <th>{t("Servidor", "Server")}</th>
                  <th>{t("Validación", "Validation")}</th>
                  <th>{t("Estado", "Status")}</th>
                  <th>{t("Modelo", "Model")}</th>
                  <th>{t("Creada", "Created")}</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {query.data.items.map((recommendation) => (
                  <tr key={recommendation.id} className="clickable" onClick={() => navigate(`/recommendations/${recommendation.id}`)}>
                    <td>
                      <div className="flex items-start gap-2.5">
                        <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-50 dark:bg-violet-950/50 text-violet-600">
                          <Sparkles className="h-4 w-4" />
                        </span>
                        <div className="min-w-0">
                          <p className="max-w-[330px] truncate text-xs font-semibold text-ink-900 dark:text-slate-100">
                            {recommendation.payload.problem || recommendation.finding_title || t("Propuesta de corrección", "Remediation proposal")}
                          </p>
                          <p className="mt-0.5 text-[10px] text-slate-400">
                            {recommendation.control_code ?? "Control"} · {recommendation.payload.commands.length} {t("comando(s)", "command(s)")}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="text-xs">{recommendation.server_name ?? "—"}</td>
                    <td>
                      <Badge
                        tone={
                          recommendation.validation_status === "dangerous"
                            ? "danger"
                            : recommendation.validation_status === "warnings"
                              ? "warning"
                              : "neutral"
                        }
                      >
                        {recommendation.validation_status === "dangerous"
                          ? t("Comandos peligrosos", "Dangerous commands")
                          : recommendation.validation_status === "warnings"
                            ? t("Con advertencias", "With warnings")
                            : t("Sin verificación", "Unverified")}
                      </Badge>
                    </td>
                    <td><RecommendationStatusBadge status={recommendation.status} /></td>
                    <td>
                      <p className="text-[11px] font-medium text-slate-600 dark:text-slate-300">{recommendation.model}</p>
                      <p className="text-[10px] text-slate-400">{recommendation.provider}</p>
                    </td>
                    <td className="whitespace-nowrap text-xs text-slate-500">{relativeTime(recommendation.created_at)}</td>
                    <td><ChevronRight className="h-4 w-4 text-slate-300" /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={query.data.page} pageSize={query.data.page_size} total={query.data.total} onPageChange={setPage} />
        </div>
      ) : (
        <div className="card">
          <EmptyState
            icon={status === "pending_review" ? <ShieldAlert className="h-5 w-5" /> : <Sparkles className="h-5 w-5" />}
            title={t("Sin recomendaciones", "No recommendations")}
            description={t(
              "Genere una propuesta desde un hallazgo abierto. Si Ollama no está disponible, la auditoría continúa funcionando.",
              "Generate a proposal from an open finding. If Ollama is unavailable, auditing continues normally.",
            )}
            action={
              <Link to="/findings" className="text-[11px] font-semibold text-accent-700 dark:text-accent-400 hover:underline">
                {t("Ir a hallazgos", "Go to findings")}
              </Link>
            }
          />
        </div>
      )}
    </>
  );
}
