import clsx from "clsx";
import {
  Bot,
  Loader2,
  MessageSquare,
  Mic,
  Send,
  Square,
  Trash2,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useLanguage } from "../context/LanguageContext";
import { useToast } from "../context/Toast";
import { ApiError, chatbotApi, type ChatHistoryEntry } from "../lib/api";

interface UiMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  audioBase64?: string | null;
  audioMime?: string | null;
  viaVoice?: boolean;
}

export function ChatbotWidget() {
  const { lang, t } = useLanguage();
  const { notify } = useToast();

  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [recording, setRecording] = useState(false);
  const [playingId, setPlayingId] = useState<string | null>(null);

  const listRef = useRef<HTMLDivElement>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, loading, open]);

  useEffect(() => {
    return () => {
      stopAudio();
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  function stopAudio() {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.src = "";
      audioRef.current = null;
    }
    setPlayingId(null);
  }

  function playBase64Audio(id: string, b64: string, mime = "audio/mpeg") {
    stopAudio();
    try {
      const audio = new Audio(`data:${mime};base64,${b64}`);
      audioRef.current = audio;
      setPlayingId(id);
      audio.onended = () => setPlayingId(null);
      audio.onerror = () => setPlayingId(null);
      void audio.play().catch(() => setPlayingId(null));
    } catch {
      setPlayingId(null);
    }
  }

  function buildHistory(current: UiMessage[]): ChatHistoryEntry[] {
    return current.slice(-10).map((m) => ({ role: m.role, text: m.text }));
  }

  async function handleSendText(textToSend?: string) {
    const clean = (textToSend ?? input).trim();
    if (!clean || loading) return;

    const userMsg: UiMessage = {
      id: crypto.randomUUID(),
      role: "user",
      text: clean,
    };
    const nextHistory = buildHistory(messages);
    setMessages((prev) => [...prev, userMsg]);
    if (!textToSend) setInput("");
    setLoading(true);

    try {
      const res = await chatbotApi.sendMessage({
        message: clean,
        language: lang,
        with_voice: voiceEnabled,
        history: nextHistory,
      });
      const assistantId = crypto.randomUUID();
      const botMsg: UiMessage = {
        id: assistantId,
        role: "assistant",
        text: res.reply,
        audioBase64: res.audio_base64,
        audioMime: res.audio_mime,
      };
      setMessages((prev) => [...prev, botMsg]);
      if (voiceEnabled && res.audio_base64) {
        playBase64Audio(assistantId, res.audio_base64, res.audio_mime ?? "audio/mpeg");
      }
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : t("No se pudo conectar con el asistente.", "Could not reach the assistant.");
      notify({ tone: "error", title: t("Error del chatbot", "Chatbot error"), message: msg });
    } finally {
      setLoading(false);
    }
  }

  async function startRecording() {
    if (recording || loading) return;
    stopAudio();
    if (!navigator.mediaDevices?.getUserMedia) {
      notify({
        tone: "error",
        title: t("Micrófono no compatible", "Microphone unsupported"),
        message: t(
          "Su navegador no soporta grabación de audio.",
          "Your browser does not support audio recording.",
        ),
      });
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : MediaRecorder.isTypeSupported("audio/webm")
          ? "audio/webm"
          : "";
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      chunksRef.current = [];

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) chunksRef.current.push(ev.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        chunksRef.current = [];
        if (blob.size < 400) return;

        setLoading(true);
        const historySnapshot = buildHistory(messages);
        try {
          const res = await chatbotApi.sendVoice(blob, {
            language: lang,
            with_voice: voiceEnabled,
            history: historySnapshot,
          });
          const userMsg: UiMessage = {
            id: crypto.randomUUID(),
            role: "user",
            text: res.transcript || t("(Mensaje de voz)", "(Voice message)"),
            viaVoice: true,
          };
          const botId = crypto.randomUUID();
          const botMsg: UiMessage = {
            id: botId,
            role: "assistant",
            text: res.reply,
            audioBase64: res.audio_base64,
            audioMime: res.audio_mime,
          };
          setMessages((prev) => [...prev, userMsg, botMsg]);
          if (voiceEnabled && res.audio_base64) {
            playBase64Audio(botId, res.audio_base64, res.audio_mime ?? "audio/mpeg");
          }
        } catch (err) {
          const msg =
            err instanceof ApiError
              ? err.message
              : t("No se pudo procesar el audio.", "Unable to process voice audio.");
          notify({ tone: "error", title: t("Error de voz", "Voice error"), message: msg });
        } finally {
          setLoading(false);
        }
      };

      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch {
      notify({
        tone: "error",
        title: t("Permiso de micrófono denegado", "Microphone permission denied"),
        message: t(
          "Autorice el acceso al micrófono en su navegador para usar el chat por voz.",
          "Allow microphone access in your browser to use voice chat.",
        ),
      });
    }
  }

  function stopRecording() {
    if (!recording || !recorderRef.current) return;
    try {
      recorderRef.current.stop();
    } finally {
      setRecording(false);
      recorderRef.current = null;
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void handleSendText();
  }

  const quickPrompts = [
    t("¿Cuál es el resumen de mi postura actual?", "Summarize my current security posture"),
    t("¿Qué hallazgos críticos o altos tengo?", "What critical or high findings do I have?"),
    t("Explícame el control CIS de SSH root", "Explain the CIS root SSH control"),
  ];

  return (
    <div className="fixed bottom-5 right-5 z-40 flex flex-col items-end gap-3">
      {open && (
        <div
          className="flex h-[540px] max-h-[80vh] w-[calc(100vw-2.5rem)] max-w-[390px] flex-col overflow-hidden rounded-2xl border border-line bg-white shadow-2xl animate-fade-up dark:bg-ink-900"
          role="dialog"
          aria-label={t("Asistente CIS por voz y texto", "CIS Voice & Text Assistant")}
        >
          {/* Header */}
          <div className="flex items-center justify-between gap-2 border-b border-line bg-ink-950 px-4 py-3 text-white">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-accent-500/20 text-accent-400">
                <Bot className="h-4 w-4" />
              </span>
              <div className="min-w-0">
                <p className="truncate text-xs font-bold">
                  {t("Asistente CIS", "CIS Assistant")}
                </p>
                <p className="truncate text-[10px] text-cyan-300/80">
                  Gemini + ElevenLabs · {t("Voz y texto", "Voice & text")}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => {
                  const next = !voiceEnabled;
                  setVoiceEnabled(next);
                  if (!next) stopAudio();
                }}
                className="rounded-lg p-1.5 text-slate-300 transition hover:bg-white/10 hover:text-white"
                title={
                  voiceEnabled
                    ? t("Silenciar respuestas por voz", "Mute voice replies")
                    : t("Activar respuestas por voz", "Enable voice replies")
                }
                aria-label={t("Alternar voz", "Toggle voice")}
              >
                {voiceEnabled ? <Volume2 className="h-4 w-4 text-accent-400" /> : <VolumeX className="h-4 w-4" />}
              </button>
              {messages.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    stopAudio();
                    setMessages([]);
                  }}
                  className="rounded-lg p-1.5 text-slate-300 transition hover:bg-white/10 hover:text-white"
                  title={t("Limpiar conversación", "Clear conversation")}
                  aria-label={t("Limpiar conversación", "Clear conversation")}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="rounded-lg p-1.5 text-slate-300 transition hover:bg-white/10 hover:text-white"
                aria-label={t("Cerrar asistente", "Close assistant")}
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div ref={listRef} className="flex-1 space-y-3 overflow-y-auto bg-surface/60 p-4 dark:bg-ink-950/60">
            {messages.length === 0 ? (
              <div className="space-y-3 pt-2">
                <div className="rounded-xl border border-line bg-white p-3.5 text-xs leading-5 text-slate-600 shadow-sm dark:bg-ink-900 dark:text-slate-300">
                  <p className="font-semibold text-ink-900 dark:text-white">
                    {t("¡Hola! Soy tu asistente de hardening.", "Hi! I'm your hardening assistant.")}
                  </p>
                  <p className="mt-1">
                    {t(
                      "Puedes escribirme o presionar el micrófono para preguntarme sobre tus servidores, hallazgos o controles CIS.",
                      "Type a question or press the microphone to ask about your servers, findings, or CIS controls.",
                    )}
                  </p>
                </div>
                <div className="space-y-1.5">
                  <p className="px-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    {t("Sugerencias", "Suggestions")}
                  </p>
                  {quickPrompts.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => void handleSendText(prompt)}
                      className="block w-full rounded-xl border border-line bg-white px-3 py-2 text-left text-[11px] font-medium text-slate-600 transition hover:border-accent-400 hover:text-ink-900 dark:bg-ink-900 dark:text-slate-300 dark:hover:text-white"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={clsx(
                    "flex flex-col gap-1",
                    msg.role === "user" ? "items-end" : "items-start",
                  )}
                >
                  <div
                    className={clsx(
                      "max-w-[86%] rounded-2xl px-3.5 py-2.5 text-xs leading-5 shadow-sm",
                      msg.role === "user"
                        ? "rounded-br-sm bg-ink-900 text-white dark:bg-accent-500 dark:text-ink-950"
                        : "rounded-bl-sm border border-line bg-white text-slate-700 dark:bg-ink-900 dark:text-slate-200",
                    )}
                  >
                    {msg.viaVoice && (
                      <span className="mb-1 inline-flex items-center gap-1 text-[9px] font-bold uppercase tracking-wider opacity-75">
                        <Mic className="h-2.5 w-2.5" /> {t("Voz", "Voice")}
                      </span>
                    )}
                    <p className="whitespace-pre-wrap break-words">{msg.text}</p>
                    {msg.role === "assistant" && msg.audioBase64 && (
                      <button
                        type="button"
                        onClick={() => {
                          if (playingId === msg.id) stopAudio();
                          else playBase64Audio(msg.id, msg.audioBase64!, msg.audioMime ?? "audio/mpeg");
                        }}
                        className="mt-2 inline-flex items-center gap-1.5 rounded-lg border border-line bg-slate-50 px-2 py-1 text-[10px] font-semibold text-accent-700 transition hover:bg-slate-100 dark:bg-ink-800 dark:text-accent-400 dark:hover:bg-ink-700"
                      >
                        {playingId === msg.id ? (
                          <>
                            <Square className="h-2.5 w-2.5 fill-current" />
                            {t("Detener audio", "Stop audio")}
                          </>
                        ) : (
                          <>
                            <Volume2 className="h-3 w-3" />
                            {t("Escuchar", "Listen")}
                          </>
                        )}
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
            {loading && (
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-accent-500" />
                {t("Procesando respuesta…", "Generating response…")}
              </div>
            )}
          </div>

          {/* Input Bar */}
          <form onSubmit={onSubmit} className="border-t border-line bg-white p-3 dark:bg-ink-900">
            {recording && (
              <div className="mb-2 flex items-center justify-between rounded-lg bg-red-50 px-3 py-1.5 text-[11px] font-semibold text-red-600 dark:bg-red-950/50 dark:text-red-300">
                <span className="flex items-center gap-2">
                  <span className="h-2 w-2 animate-ping rounded-full bg-red-500" />
                  {t("Grabando voz… presiona detener al terminar", "Recording voice… press stop when done")}
                </span>
              </div>
            )}
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => (recording ? stopRecording() : void startRecording())}
                disabled={loading}
                className={clsx(
                  "flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border transition",
                  recording
                    ? "border-red-500 bg-red-600 text-white shadow-sm hover:bg-red-700"
                    : "border-line bg-slate-50 text-slate-600 hover:border-accent-400 hover:text-accent-600 dark:bg-ink-800 dark:text-slate-300 dark:hover:text-accent-400",
                )}
                title={
                  recording
                    ? t("Detener y enviar voz", "Stop & send voice")
                    : t("Hablar por micrófono", "Speak with microphone")
                }
                aria-label={recording ? t("Detener grabación", "Stop recording") : t("Grabar voz", "Record voice")}
              >
                {recording ? <Square className="h-4 w-4 fill-current" /> : <Mic className="h-4 w-4" />}
              </button>
              <input
                type="text"
                className="input py-2 text-xs"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={t("Escribe o usa el micrófono…", "Type or use microphone…")}
                disabled={loading || recording}
              />
              <button
                type="submit"
                disabled={loading || recording || !input.trim()}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-ink-900 text-white transition hover:bg-ink-800 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-accent-500 dark:text-ink-950 dark:hover:bg-accent-400"
                aria-label={t("Enviar mensaje", "Send message")}
              >
                <Send className="h-4 w-4" />
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Floating Toggle Button */}
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="group flex h-13 items-center gap-2.5 rounded-full border border-white/10 bg-ink-950 px-4 py-3 text-xs font-bold text-white shadow-lift transition hover:-translate-y-0.5 hover:bg-ink-900 dark:border-accent-500/30 dark:bg-accent-500 dark:text-ink-950 dark:hover:bg-accent-400"
        aria-label={t("Abrir asistente por voz y texto", "Open voice & text assistant")}
      >
        {open ? (
          <X className="h-5 w-5" />
        ) : (
          <>
            <MessageSquare className="h-4 w-4 text-accent-400 dark:text-ink-950" />
            <span>{t("Asistente IA", "AI Assistant")}</span>
            <Mic className="h-3.5 w-3.5 opacity-80" />
          </>
        )}
      </button>
    </div>
  );
}
