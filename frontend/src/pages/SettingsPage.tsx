import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  CircleSlash,
  Clock3,
  Cpu,
  Database,
  KeyRound,
  Languages,
  LockKeyhole,
  Moon,
  Plus,
  ServerCog,
  ShieldCheck,
  Sun,
  Trash2,
  Workflow,
} from "lucide-react";
import { useState } from "react";
import {
  Alert,
  Badge,
  Button,
  Card,
  CopyButton,
  EmptyState,
  ErrorState,
  FormField,
  Input,
  Modal,
  PageLoader,
  PageHeader,
  SectionHeader,
} from "../components/ui";
import { useLanguage } from "../context/LanguageContext";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/Toast";
import { ApiError, settingsApi } from "../lib/api";
import { dateTime, relativeTime } from "../lib/format";
import type { ApiTokenCreated } from "../types";

export function SettingsPage() {
  const { notify } = useToast();
  const { theme, setTheme } = useTheme();
  const { lang, setLang, t } = useLanguage();
  const queryClient = useQueryClient();
  const [tokenOpen, setTokenOpen] = useState(false);
  const [createdToken, setCreatedToken] = useState<ApiTokenCreated | null>(null);
  const [name, setName] = useState("");
  const [scopes, setScopes] = useState<string[]>(["automation:execute"]);
  const [days, setDays] = useState(365);
  const [error, setError] = useState<string | null>(null);

  const systemQuery = useQuery({ queryKey: ["settings", "system"], queryFn: settingsApi.get });
  const tokensQuery = useQuery({ queryKey: ["settings", "tokens"], queryFn: settingsApi.tokens });

  const createMutation = useMutation({
    mutationFn: () => settingsApi.createToken({ name: name.trim(), scopes, expires_in_days: days }),
    onSuccess: (token) => {
      setTokenOpen(false);
      setCreatedToken(token);
      setName("");
      void queryClient.invalidateQueries({ queryKey: ["settings", "tokens"] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "No fue posible crear el token."),
  });
  const revokeMutation = useMutation({
    mutationFn: (id: string) => settingsApi.revokeToken(id),
    onSuccess: () => {
      notify({ tone: "success", title: "Token revocado" });
      void queryClient.invalidateQueries({ queryKey: ["settings", "tokens"] });
    },
    onError: (err) => notify({ tone: "error", title: "No se pudo revocar", message: err instanceof ApiError ? err.message : undefined }),
  });

  if (systemQuery.isLoading) return <PageLoader label={t("Cargando configuración…", "Loading settings…")} />;
  if (systemQuery.isError || !systemQuery.data) {
    return (
      <ErrorState
        message={t("No se pudo consultar el estado del sistema.", "Unable to retrieve system status.")}
        onRetry={() => void systemQuery.refetch()}
      />
    );
  }
  const system = systemQuery.data;
  const aiAvailable = system.ai.enabled && system.ai.available;

  return (
    <>
      <PageHeader
        kicker={t("Operación de la plataforma", "Platform operations")}
        title={t("Configuración", "Settings")}
        description={t(
          "Estado de integraciones, apariencia, idioma, tokens de automatización y controles de seguridad del despliegue.",
          "Integration status, appearance, language, automation tokens, and deployment security controls.",
        )}
      />

      <div className="grid gap-5 xl:grid-cols-12">
        <div className="space-y-5 xl:col-span-7">
          <Card className="p-5">
            <SectionHeader
              title={t("Estado del sistema", "System status")}
              description={t("Datos leídos de la configuración del backend.", "Values read from backend configuration.")}
            />
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-line p-4">
                <div className="flex items-center justify-between">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-slate-500 dark:bg-ink-800 dark:text-slate-300"><Cpu className="h-4 w-4" /></span>
                  <Badge tone="neutral">{system.environment}</Badge>
                </div>
                <p className="mt-3 text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("Producto", "Product")}</p>
                <p className="mt-0.5 text-sm font-bold text-ink-900 dark:text-slate-100">{system.product}</p>
                <p className="text-[10px] text-slate-400">{t("Versión", "Version")} {system.version}</p>
              </div>
              <div className="rounded-xl border border-line p-4">
                <div className="flex items-center justify-between">
                  <span className={clsx("flex h-8 w-8 items-center justify-center rounded-lg", aiAvailable ? "bg-violet-50 text-violet-600 dark:bg-violet-950/60 dark:text-violet-400" : "bg-slate-100 text-slate-500 dark:bg-ink-800 dark:text-slate-300")}><Bot className="h-4 w-4" /></span>
                  <Badge tone={aiAvailable ? "success" : "neutral"} dot>{aiAvailable ? t("Disponible", "Available") : t("No disponible", "Unavailable")}</Badge>
                </div>
                <p className="mt-3 text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("Asistente IA", "AI Assistant")}</p>
                <p className="mt-0.5 text-sm font-bold text-ink-900 dark:text-slate-100">{system.ai.model}</p>
                <p className="text-[10px] text-slate-400">
                  {system.ai.enabled ? (system.ai.available ? t("Ollama responde", "Ollama online") : t("Ollama sin conexión", "Ollama unreachable")) : t("Deshabilitado por configuración", "Disabled by config")}
                </p>
              </div>
              <div className="rounded-xl border border-line p-4">
                <div className="flex items-center justify-between">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-50 text-accent-700 dark:bg-cyan-950/60 dark:text-accent-400"><ServerCog className="h-4 w-4" /></span>
                  <Badge tone={system.simulated_connector_enabled ? "warning" : "success"}>{system.simulated_connector_enabled ? t("Activo", "Enabled") : t("Desactivado", "Disabled")}</Badge>
                </div>
                <p className="mt-3 text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("Conector simulado", "Simulated connector")}</p>
                <p className="mt-0.5 text-sm font-bold text-ink-900 dark:text-slate-100">{system.simulated_connector_enabled ? t("Modo pruebas", "Testing mode") : t("Solo SSH real", "Real SSH only")}</p>
                <p className="text-[10px] text-slate-400">{t("No debe habilitarse en producción.", "Must not be enabled in production.")}</p>
              </div>
              <div className="rounded-xl border border-line p-4">
                <div className="flex items-center justify-between">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-slate-500 dark:bg-ink-800 dark:text-slate-300"><LockKeyhole className="h-4 w-4" /></span>
                  <Badge tone={system.private_targets_enabled ? "warning" : "neutral"}>{system.private_targets_enabled ? t("Habilitado", "Allowed") : t("Bloqueado", "Blocked")}</Badge>
                </div>
                <p className="mt-3 text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("Objetivos privados", "Private targets")}</p>
                <p className="mt-0.5 text-sm font-bold text-ink-900 dark:text-slate-100">{system.private_targets_enabled ? t("Permitidos con autorización", "Allowed when authorized") : t("Requieren habilitación", "Require enablement")}</p>
                <p className="text-[10px] text-slate-400">{t("Loopback y metadatos siempre bloqueados.", "Loopback and cloud metadata always blocked.")}</p>
              </div>
            </div>
            <div className="mt-4 flex items-start gap-3 rounded-xl border border-line bg-slate-50/60 p-3.5 text-[10px] leading-5 text-slate-500 dark:bg-ink-800/60 dark:text-slate-400">
              <Database className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              {t("Almacenamiento de reportes", "Reports storage")}: <span className="break-all font-mono">{system.reports_storage}</span> · {t("Ejecuciones simultáneas", "Max concurrent runs")}: {system.audit_max_concurrent_runs}
            </div>
          </Card>

          <Card className="p-5">
            <SectionHeader
              title={t("Tokens de automatización", "Automation tokens")}
              description={t("Usados por n8n con alcance limitado. El token completo se muestra una única vez.", "Used by n8n with scoped access. Full token is shown only once.")}
              action={<Button size="sm" icon={<Plus className="h-4 w-4" />} onClick={() => { setError(null); setTokenOpen(true); }}>{t("Crear token", "Create token")}</Button>}
            />
            {tokensQuery.isLoading ? (
              <p className="mt-4 text-xs text-slate-400">Cargando tokens…</p>
            ) : tokensQuery.data?.length ? (
              <div className="mt-4 space-y-3">
                {tokensQuery.data.map((token) => (
                  <div key={token.id} className="rounded-xl border border-line p-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex items-start gap-2.5">
                        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-slate-500 dark:bg-ink-800 dark:text-slate-300"><KeyRound className="h-4 w-4" /></span>
                        <div>
                          <p className="text-xs font-bold text-ink-900 dark:text-slate-100">{token.name}</p>
                          <p className="font-mono text-[10px] text-slate-400">{token.token_prefix}••••••••</p>
                          <div className="mt-1.5 flex flex-wrap gap-1">
                            {token.scopes.map((scope) => <Badge key={scope} tone="neutral">{scope}</Badge>)}
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge tone={token.revoked_at ? "danger" : "success"}>{token.revoked_at ? "Revocado" : "Activo"}</Badge>
                        {!token.revoked_at && (
                          <Button
                            variant="secondary"
                            size="sm"
                            icon={<Trash2 className="h-3.5 w-3.5" />}
                            onClick={() => {
                              if (window.confirm("¿Revocar este token? n8n dejará de autenticarse con él.")) revokeMutation.mutate(token.id);
                            }}
                          >
                            Revocar
                          </Button>
                        )}
                      </div>
                    </div>
                    <div className="mt-3 flex flex-wrap gap-4 border-t border-line pt-2.5 text-[10px] text-slate-400">
                      <span>Creado: {dateTime(token.created_at)}</span>
                      <span>Expira: {dateTime(token.expires_at)}</span>
                      <span>Último uso: {token.last_used_at ? relativeTime(token.last_used_at) : "nunca"}</span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState icon={<KeyRound className="h-5 w-5" />} title="Sin tokens" description="Cree un token para conectar n8n mediante endpoints autenticados." />
            )}
          </Card>
        </div>

        <div className="space-y-5 xl:col-span-5">
          <Card className="p-5">
            <SectionHeader
              title={t("Apariencia", "Appearance")}
              description={t(
                "Seleccione el fondo claro u oscuro de la consola. La preferencia se guarda en este navegador.",
                "Select light or dark mode for the console. Preference is saved in this browser.",
              )}
            />
            <div className="mt-4 grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={clsx(
                  "flex items-center gap-3 rounded-xl border p-3.5 text-left transition",
                  theme === "light"
                    ? "border-accent-500 bg-cyan-50/70 ring-1 ring-accent-500/30 dark:bg-cyan-950/40"
                    : "border-line hover:bg-slate-50 dark:hover:bg-white/[0.03]",
                )}
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-amber-100 text-amber-600 dark:bg-amber-950/70 dark:text-amber-400">
                  <Sun className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-ink-900 dark:text-slate-100">{t("Fondo claro", "Light mode")}</p>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">{t("Alta luminosidad", "High brightness")}</p>
                </div>
              </button>
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={clsx(
                  "flex items-center gap-3 rounded-xl border p-3.5 text-left transition",
                  theme === "dark"
                    ? "border-accent-500 bg-cyan-50/70 ring-1 ring-accent-500/30 dark:bg-cyan-950/40"
                    : "border-line hover:bg-slate-50 dark:hover:bg-white/[0.03]",
                )}
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-ink-900 text-cyan-300 dark:bg-ink-800">
                  <Moon className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-ink-900 dark:text-slate-100">{t("Fondo oscuro", "Dark mode")}</p>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">{t("Menor fatiga visual", "Low eye strain")}</p>
                </div>
              </button>
            </div>
          </Card>

          <Card className="p-5">
            <SectionHeader
              title={t("Idioma / Language", "Language / Idioma")}
              description={t(
                "Cambie el idioma de la interfaz entre español e inglés.",
                "Switch the interface language between Spanish and English.",
              )}
            />
            <div className="mt-4 grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setLang("es")}
                className={clsx(
                  "flex items-center gap-3 rounded-xl border p-3.5 text-left transition",
                  lang === "es"
                    ? "border-accent-500 bg-cyan-50/70 ring-1 ring-accent-500/30 dark:bg-cyan-950/40"
                    : "border-line hover:bg-slate-50 dark:hover:bg-white/[0.03]",
                )}
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-cyan-50 text-xs font-bold text-accent-700 dark:bg-cyan-950/60 dark:text-accent-400">
                  ES
                </span>
                <div>
                  <p className="text-xs font-bold text-ink-900 dark:text-slate-100">Español</p>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">Spanish</p>
                </div>
              </button>
              <button
                type="button"
                onClick={() => setLang("en")}
                className={clsx(
                  "flex items-center gap-3 rounded-xl border p-3.5 text-left transition",
                  lang === "en"
                    ? "border-accent-500 bg-cyan-50/70 ring-1 ring-accent-500/30 dark:bg-cyan-950/40"
                    : "border-line hover:bg-slate-50 dark:hover:bg-white/[0.03]",
                )}
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-xs font-bold text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                  <Languages className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-ink-900 dark:text-slate-100">English</p>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">Inglés</p>
                </div>
              </button>
            </div>
          </Card>

          <Card className="p-5">
            <SectionHeader title={t("Postura de seguridad", "Security posture")} />
            <div className="mt-4 space-y-3">
              {[
                { icon: <ShieldCheck className="h-4 w-4" />, title: t("RBAC en backend", "Backend RBAC"), text: t("Cada endpoint verifica permisos y organización.", "Every endpoint enforces permissions and tenant scope.") },
                { icon: <LockKeyhole className="h-4 w-4" />, title: t("Credenciales cifradas", "Encrypted credentials"), text: t("Fernet con clave externa; nunca se devuelven por API.", "Fernet with external key; never returned by API.") },
                { icon: <CircleSlash className="h-4 w-4" />, title: t("Solo lectura", "Read-only"), text: t("No existe ejecución de correcciones ni shells interactivas.", "No remediation execution or interactive shells.") },
                { icon: <Clock3 className="h-4 w-4" />, title: t("Bitácora append-only", "Append-only audit log"), text: t("Trigger en PostgreSQL contra update/delete.", "PostgreSQL trigger blocking updates and deletes.") },
              ].map((item) => (
                <div key={item.title} className="flex items-start gap-2.5">
                  <span className="mt-0.5 text-accent-600 dark:text-accent-400">{item.icon}</span>
                  <div>
                    <p className="text-xs font-semibold text-ink-900 dark:text-slate-100">{item.title}</p>
                    <p className="mt-0.5 text-[10px] leading-5 text-slate-500 dark:text-slate-400">{item.text}</p>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card className="border-amber-200 bg-amber-50/50 p-5 dark:border-amber-800/60 dark:bg-amber-950/30">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600 dark:text-amber-400" />
              <div>
                <p className="text-xs font-bold text-amber-950 dark:text-amber-200">{t("Checklist para producción", "Production checklist")}</p>
                <ul className="mt-2 space-y-1.5 text-[10px] leading-5 text-amber-900/80 dark:text-amber-300/80">
                  <li>• {t("HTTPS y cookies", "HTTPS and")} <code className="font-mono">Secure</code> {t("", "cookies")}.</li>
                  <li>• {t("Conector simulado desactivado.", "Simulated connector disabled.")}</li>
                  <li>• {t("Backups de PostgreSQL y de la clave Fernet.", "Backups of PostgreSQL and Fernet key.")}</li>
                  <li>• {t("Ollama aislado en red interna.", "Ollama isolated on internal network.")}</li>
                  <li>• {t("Revisión de AUDIT_ALLOWED_CIDRS.", "Review of AUDIT_ALLOWED_CIDRS.")}</li>
                </ul>
              </div>
            </div>
          </Card>

          <Card className="p-5">
            <SectionHeader title={t("Limitaciones", "Limitations")} />
            <p className="mt-3 text-[11px] leading-6 text-slate-500 dark:text-slate-400">
              {t(
                "La plataforma evalúa controles de configuración, no vulnerabilidades de aplicación. Un score alto no certifica el servidor ni reemplaza pruebas de penetración, gestión de parches o revisión de arquitectura.",
                "The platform evaluates configuration controls, not application vulnerabilities. A high score does not certify a server or replace penetration testing, patch management, or architecture reviews.",
              )}
            </p>
          </Card>
        </div>
      </div>

      <Modal
        open={tokenOpen}
        onClose={() => setTokenOpen(false)}
        title="Crear token de automatización"
        description="El token se muestra una sola vez. Guárdelo en el gestor de credenciales de n8n."
        footer={
          <>
            <Button variant="secondary" onClick={() => setTokenOpen(false)}>Cancelar</Button>
            <Button
              loading={createMutation.isPending}
              disabled={!name.trim() || scopes.length === 0}
              onClick={() => { setError(null); createMutation.mutate(); }}
            >
              Generar token
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          {error && <Alert tone="danger">{error}</Alert>}
          <FormField label="Nombre" required hint="Por ejemplo: n8n producción.">
            <Input value={name} onChange={(event) => setName(event.target.value)} maxLength={150} />
          </FormField>
          <div>
            <span className="label">Alcances</span>
            <div className="space-y-2">
              {[
                ["automation:execute", "Ejecutar auditorías programadas y detectar hallazgos persistentes"],
                ["automation:recommendations", "Solicitar propuestas de IA para hallazgos sin propuesta"],
                ["automation:reports", "Generar reportes ejecutivos por lote"],
              ].map(([scope, description]) => (
                <label key={scope} className={clsx("flex cursor-pointer items-start gap-2 rounded-xl border p-3 text-xs transition", scopes.includes(scope) ? "border-accent-400 bg-cyan-50/60 dark:bg-cyan-950/40" : "border-line hover:bg-slate-50 dark:hover:bg-white/[0.03]")}>
                  <input
                    type="checkbox"
                    className="mt-0.5 h-4 w-4 rounded border-slate-300 text-accent-600 dark:border-slate-600"
                    checked={scopes.includes(scope)}
                    onChange={(event) => setScopes((current) => event.target.checked ? [...current, scope] : current.filter((item) => item !== scope))}
                  />
                  <span>
                    <span className="block font-mono text-[10px] font-semibold text-ink-900 dark:text-slate-100">{scope}</span>
                    <span className="text-[10px] text-slate-400">{description}</span>
                  </span>
                </label>
              ))}
            </div>
          </div>
          <FormField label="Expiración" required>
            <select className="select" value={days} onChange={(event) => setDays(Number(event.target.value))}>
              <option value={30}>30 días</option>
              <option value={90}>90 días</option>
              <option value={365}>1 año</option>
              <option value={730}>2 años</option>
            </select>
          </FormField>
          <Alert tone="warning">
            El token tiene acceso acotado a automatización. No puede administrar usuarios ni leer credenciales.
          </Alert>
        </div>
      </Modal>

      <Modal
        open={Boolean(createdToken)}
        onClose={() => setCreatedToken(null)}
        title="Token generado"
        description="Guárdelo ahora. No se volverá a mostrar."
        footer={<Button onClick={() => setCreatedToken(null)}>He guardado el token</Button>}
      >
        {createdToken && (
          <div className="space-y-4">
            <Alert tone="warning" title="Única visualización">
              Si pierde este token, deberá revocarlo y crear uno nuevo.
            </Alert>
            <div className="rounded-xl border border-line bg-slate-50 p-3 dark:bg-ink-800/70">
              <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Token</p>
              <p className="mt-1 break-all font-mono text-[11px] leading-5 text-slate-700 dark:text-slate-200">{createdToken.token}</p>
              <div className="mt-2"><CopyButton value={createdToken.token} label="Copiar token" /></div>
            </div>
            <div className="flex items-center gap-2 text-[10px] text-slate-400">
              <Workflow className="h-3.5 w-3.5" />
              Configure el header <code className="font-mono">X-API-Key</code> en n8n.
            </div>
          </div>
        )}
      </Modal>
    </>
  );
}
