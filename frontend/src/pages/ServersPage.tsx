import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { ChevronRight, Plus, Server as ServerIcon, ShieldAlert, Wifi } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ServerFormModal } from "../components/ServerFormModal";
import {
  Badge,
  Button,
  EmptyState,
  ErrorState,
  PageHeader,
  Pagination,
  ScoreBar,
  ScoreLabel,
  SearchField,
  ServerStatusBadge,
  TableSkeleton,
} from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { serversApi } from "../lib/api";
import { environmentLabel, relativeTime } from "../lib/format";
import { useDebouncedValue } from "../lib/hooks";
import type { Server } from "../types";

export function ServersPage() {
  const { hasPermission } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search, 300);
  const [environment, setEnvironment] = useState("");
  const [status, setStatus] = useState("");
  const [active, setActive] = useState("true");
  const [page, setPage] = useState(1);
  const [formOpen, setFormOpen] = useState(false);

  const query = useQuery({
    queryKey: ["servers", "list", debouncedSearch, environment, status, active, page],
    queryFn: () =>
      serversApi.list({
        search: debouncedSearch || undefined,
        environment: environment || undefined,
        status: status || undefined,
        is_active: active === "" ? undefined : active,
        page,
        page_size: 20,
      }),
    placeholderData: keepPreviousData,
  });

  const canManage = hasPermission("servers:manage");

  function updateFilter(setter: (value: string) => void, value: string) {
    setter(value);
    setPage(1);
  }

  return (
    <>
      <PageHeader
        kicker={t("Inventario autorizado", "Authorized inventory")}
        title={t("Servidores", "Servers")}
        description={t(
          "Objetivos registrados para auditoría. Cada conexión requiere autorización explícita y usa solo comprobaciones de lectura.",
          "Registered targets for auditing. Each connection requires explicit authorization and runs read-only checks only.",
        )}
        actions={
          canManage ? (
            <Button icon={<Plus className="h-4 w-4" />} onClick={() => setFormOpen(true)}>
              {t("Registrar servidor", "Register server")}
            </Button>
          ) : undefined
        }
      />

      <div className="card mb-5 p-3">
        <div className="grid gap-2.5 lg:grid-cols-[1.4fr_repeat(3,minmax(0,0.65fr))]">
          <SearchField
            value={search}
            onChange={(value) => updateFilter(setSearch, value)}
            placeholder={t("Buscar por nombre, hostname o IP…", "Search by name, hostname or IP…")}
          />
          <select className="select py-2 text-xs" value={environment} onChange={(event) => updateFilter(setEnvironment, event.target.value)} aria-label={t("Entorno", "Environment")}>
            <option value="">{t("Todos los entornos", "All environments")}</option>
            <option value="production">{t("Producción", "Production")}</option>
            <option value="staging">{t("Pruebas", "Staging")}</option>
            <option value="development">{t("Desarrollo", "Development")}</option>
          </select>
          <select className="select py-2 text-xs" value={status} onChange={(event) => updateFilter(setStatus, event.target.value)} aria-label={t("Estado", "Status")}>
            <option value="">{t("Todos los estados", "All statuses")}</option>
            <option value="online">{t("En línea", "Online")}</option>
            <option value="offline">{t("Sin conexión", "Offline")}</option>
            <option value="auth_error">{t("Error de autenticación", "Auth error")}</option>
            <option value="pending">{t("Pendiente", "Pending")}</option>
            <option value="disabled">{t("Desactivado", "Disabled")}</option>
          </select>
          <select className="select py-2 text-xs" value={active} onChange={(event) => updateFilter(setActive, event.target.value)} aria-label={t("Activo", "Active")}>
            <option value="true">{t("Solo activos", "Active only")}</option>
            <option value="false">{t("Solo inactivos", "Inactive only")}</option>
            <option value="">{t("Todos", "All")}</option>
          </select>
        </div>
      </div>

      {query.isLoading ? (
        <TableSkeleton rows={7} cols={6} />
      ) : query.isError ? (
        <ErrorState message={t("No se pudo consultar el inventario.", "Unable to load server inventory.")} onRetry={() => void query.refetch()} />
      ) : (
        <div className="table-shell">
          <div className="flex items-center justify-between border-b border-line bg-white dark:bg-ink-900 px-4 py-3">
            <p className="text-xs font-semibold text-slate-500">
              {query.data?.total ?? 0} {t("servidor(es) en el inventario", "server(s) in inventory")}
            </p>
            <div className="flex items-center gap-2 text-[10px] text-slate-400">
              <Wifi className="h-3.5 w-3.5" />
              {t("Último chequeo de conectividad por servidor", "Latest connectivity check per server")}
            </div>
          </div>
          {query.data?.items.length ? (
            <>
              <div className="overflow-x-auto">
                <table className="data-table min-w-[980px]">
                  <thead>
                    <tr>
                      <th>{t("Servidor", "Server")}</th>
                      <th>{t("Destino", "Target")}</th>
                      <th>{t("Entorno", "Environment")}</th>
                      <th>{t("Estado", "Status")}</th>
                      <th>{t("Cumplimiento", "Compliance")}</th>
                      <th>{t("Hallazgos", "Findings")}</th>
                      <th>{t("Última auditoría", "Last audit")}</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {query.data.items.map((server) => (
                      <tr key={server.id} className="clickable" onClick={() => navigate(`/servers/${server.id}`)}>
                        <td>
                          <div className="flex items-start gap-3">
                            <span
                              className={clsx(
                                "mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl",
                                server.is_simulated ? "bg-amber-50 dark:bg-amber-950/50 text-amber-600" : "bg-slate-100 dark:bg-ink-800 text-slate-500",
                              )}
                            >
                              <ServerIcon className="h-4 w-4" />
                            </span>
                            <div className="min-w-0">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <span className="max-w-[220px] truncate text-xs font-bold text-ink-900 dark:text-slate-100">
                                  {server.name}
                                </span>
                                {server.is_simulated && <Badge tone="warning">{t("Simulado", "Simulated")}</Badge>}
                                {!server.authorization_confirmed && <Badge tone="danger">{t("Sin autorizar", "Unauthorized")}</Badge>}
                              </div>
                              <p className="mt-0.5 truncate text-[10px] text-slate-400">
                                {server.os_family} {server.os_version} · {server.default_profile_name ?? t("Sin perfil", "No profile")}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td>
                          <p className="font-mono text-[11px] text-slate-700 dark:text-slate-200">{server.ip_address}:{server.port}</p>
                          <p className="mt-0.5 text-[10px] text-slate-400">{server.hostname}</p>
                        </td>
                        <td>
                          <span className="text-xs text-slate-600 dark:text-slate-300">{environmentLabel[server.environment]}</span>
                        </td>
                        <td>
                          <ServerStatusBadge status={server.status} />
                        </td>
                        <td className="min-w-[126px]">
                          <div className="flex items-center justify-between gap-2">
                            <ScoreLabel score={server.last_score} />
                            <span className="text-[10px] text-slate-400">score</span>
                          </div>
                          <ScoreBar score={server.last_score} className="mt-1.5" />
                        </td>
                        <td>
                          <div className="flex items-center gap-1.5">
                            {server.active_findings > 0 ? (
                              <>
                                <ShieldAlert className="h-3.5 w-3.5 text-red-500" />
                                <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">{server.active_findings}</span>
                              </>
                            ) : (
                              <span className="text-[10px] text-slate-400">{t("Sin activos", "None active")}</span>
                            )}
                          </div>
                        </td>
                        <td className="whitespace-nowrap text-xs text-slate-500">
                          {server.last_audit_at ? relativeTime(server.last_audit_at) : t("Nunca", "Never")}
                        </td>
                        <td>
                          <ChevronRight className="h-4 w-4 text-slate-300" />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination
                page={query.data.page}
                pageSize={query.data.page_size}
                total={query.data.total}
                onPageChange={setPage}
              />
            </>
          ) : (
            <EmptyState
              icon={<ServerIcon className="h-5 w-5" />}
              title={t("No hay servidores que coincidan", "No matching servers")}
              description={
                search || environment || status
                  ? t("Ajuste los filtros o registre un nuevo servidor autorizado.", "Adjust your filters or register a new authorized server.")
                  : t("Registre el primer servidor y confirme la autorización explícita para auditarlo.", "Register your first server and confirm explicit authorization to audit it.")
              }
              action={
                canManage ? (
                  <Button icon={<Plus className="h-4 w-4" />} onClick={() => setFormOpen(true)}>
                    {t("Registrar servidor", "Register server")}
                  </Button>
                ) : undefined
              }
            />
          )}
        </div>
      )}

      <ServerFormModal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        onSaved={() => void query.refetch()}
      />
    </>
  );
}
