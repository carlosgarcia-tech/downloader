import { useCallback, useRef, useState, type DragEvent, type FormEvent } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { api } from "../services/api";
import type { AudioFormat, CreateJobRequest, VideoQuality } from "../types/api";
import { invalidUrls, parseUrls } from "../lib/urls";
import { pluralize } from "../lib/text";
import { cn } from "../lib/utils";
import { useToast } from "../hooks/useToast";
import {
  AlertIcon,
  ClipboardIcon,
  DownloadIcon,
  LinkIcon,
  MusicIcon,
  SpinnerIcon,
  VideoIcon,
  XIcon,
} from "./icons";

const AUDIO_FORMATS: AudioFormat[] = ["mp3", "m4a", "flac"];
const AUDIO_QUALITIES = ["320", "256", "192", "128"];
const VIDEO_QUALITIES: VideoQuality[] = ["best", "2160", "1440", "1080", "720", "480"];

const PLACEHOLDER = `https://music.youtube.com/playlist?list=...
https://youtube.com/watch?v=...
(uno por línea)`;

const INITIAL_FORM: CreateJobRequest = {
  urls: "",
  mode: "audio",
  audio_format: "mp3",
  audio_quality: "320",
  video_quality: "best",
  folder: "",
};

const labelClass = "block text-xs font-medium tracking-wide text-[var(--text-label)]";

interface FormProps {
  onCreated?: () => void | Promise<void>;
}

export function Form({ onCreated }: FormProps) {
  const urlsRef = useRef<HTMLTextAreaElement>(null);
  const reduced = Boolean(useReducedMotion());
  const { showToast } = useToast();

  const [form, setForm] = useState<CreateJobRequest>(INITIAL_FORM);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const urls = parseUrls(form.urls);

  const appendUrls = useCallback((raw: string) => {
    const incoming = parseUrls(raw);
    if (incoming.length === 0) return;
    setError(null);
    setForm((current) => ({
      ...current,
      urls: parseUrls(`${current.urls}\n${incoming.join("\n")}`).join("\n"),
    }));
  }, []);

  const handlePaste = useCallback(async () => {
    try {
      appendUrls(await navigator.clipboard.readText());
    } catch {
      // Clipboard access denied — the user can still paste manually.
    }
  }, [appendUrls]);

  const handleDrop = useCallback(
    (event: DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      setDragOver(false);
      appendUrls(event.dataTransfer.getData("text/plain"));
    },
    [appendUrls],
  );

  const handleSubmit = useCallback(
    async (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();

      if (urls.length === 0) {
        setError("Pega al menos un enlace de YouTube para empezar.");
        urlsRef.current?.focus();
        return;
      }

      const rejected = invalidUrls(urls);
      if (rejected.length > 0) {
        const shown = rejected.slice(0, 3).join(", ");
        const extra = rejected.length > 3 ? ` y ${rejected.length - 3} más` : "";
        setError(
          `Solo se aceptan enlaces de YouTube o YouTube Music. Corrige: ${shown}${extra}`,
        );
        urlsRef.current?.focus();
        return;
      }

      setError(null);
      setIsSubmitting(true);

      try {
        await api.createJobs({ ...form, urls: urls.join("\n") });
        setForm((current) => ({ ...current, urls: "" }));
        showToast("success", pluralize(urls.length, "descarga encolada", "descargas encoladas"));
        await onCreated?.();
      } catch (submitError) {
        const message =
          submitError instanceof Error
            ? submitError.message
            : "No se pudo encolar la descarga.";
        setError(message);
        showToast("error", message);
      } finally {
        setIsSubmitting(false);
      }
    },
    [form, onCreated, showToast, urls],
  );

  const update = <K extends keyof CreateJobRequest>(
    key: K,
    value: CreateJobRequest[K],
  ) => setForm((current) => ({ ...current, [key]: value }));

  return (
    <form
      className="glass rounded-[var(--radius-card)] p-5 sm:p-6"
      onSubmit={handleSubmit}
      noValidate
    >
      <div className="mb-5 flex items-start justify-between gap-3">
        <div>
          <p className="eyebrow">Nueva descarga</p>
          <h2 className="mt-1 text-xl text-[var(--foreground)]">Pega tus enlaces</h2>
        </div>
        {form.urls && (
          <button
            type="button"
            onClick={() => {
              setForm((current) => ({ ...current, urls: "" }));
              setError(null);
            }}
            disabled={isSubmitting}
            className="press inline-flex items-center gap-1.5 rounded-xl px-2.5 py-1.5 text-xs text-[var(--text-muted)] transition-colors hover:bg-white/5 hover:text-[var(--foreground)] disabled:opacity-50"
          >
            <XIcon size={14} />
            Limpiar
          </button>
        )}
      </div>

      <div className="space-y-5">
        <div className="space-y-2">
          <div className="flex items-center justify-between gap-3">
            <label htmlFor="urls" className={cn(labelClass, "flex items-center gap-2")}>
              <LinkIcon size={15} />
              Enlaces de YouTube / YouTube Music
            </label>
            {urls.length > 0 && (
              <span className="glass-chip rounded-full px-2.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[var(--text-secondary)]">
                {pluralize(urls.length, "enlace", "enlaces")}
              </span>
            )}
          </div>

          <div
            className={cn(
              "relative rounded-2xl transition-shadow",
              dragOver && "ring-2 ring-white/25 ring-offset-2 ring-offset-[var(--background)]",
            )}
            onDragOver={(event) => {
              event.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={(event) => {
              event.preventDefault();
              setDragOver(false);
            }}
            onDrop={handleDrop}
          >
            <span className="pointer-events-none absolute left-3.5 top-3.5 text-[var(--text-muted)]">
              <LinkIcon size={16} />
            </span>
            <textarea
              ref={urlsRef}
              id="urls"
              name="urls"
              rows={4}
              value={form.urls}
              placeholder={PLACEHOLDER}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? "urls-error" : undefined}
              onChange={(event) => {
                setError(null);
                update("urls", event.target.value);
              }}
              className="min-h-[7.5rem] w-full resize-none rounded-2xl border border-[var(--glass-border)] bg-white/5 pb-12 pl-10 pr-3 pt-3 font-mono text-xs leading-relaxed text-[var(--foreground)] placeholder:text-[var(--text-muted)] focus:border-[var(--glass-border-strong)] focus:bg-white/10 focus:outline-none"
            />

            <button
              type="button"
              onClick={handlePaste}
              disabled={isSubmitting}
              aria-label="Pegar desde el portapapeles"
              className="press glass-chip absolute bottom-2.5 right-2.5 inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs text-[var(--text-secondary)] transition-colors hover:text-[var(--foreground)] disabled:opacity-50"
            >
              <ClipboardIcon size={13} />
              Pegar
            </button>

            <AnimatePresence>
              {dragOver && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-1.5 rounded-2xl border border-dashed border-white/25 bg-background/70 text-[var(--foreground)]"
                >
                  <DownloadIcon size={28} />
                  <span className="text-sm font-medium">Suelta los enlaces aquí</span>
                  <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                    Playlists y álbumes se detectan solos
                  </span>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          <AnimatePresence>
            {error && (
              <motion.p
                id="urls-error"
                role="alert"
                initial={{ opacity: 0, y: -4 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="flex items-start gap-1.5 text-xs text-[var(--danger)]"
              >
                <AlertIcon size={14} className="mt-0.5 shrink-0" />
                <span className="break-words">{error}</span>
              </motion.p>
            )}
          </AnimatePresence>
        </div>

        <div className="space-y-2">
          <span className={labelClass}>Modo de descarga</span>
          <div
            className="glass-chip grid grid-cols-2 gap-1 rounded-2xl p-1"
            role="radiogroup"
            aria-label="Modo de descarga"
          >
            {(["audio", "video"] as const).map((mode) => {
              const active = form.mode === mode;
              return (
                <button
                  key={mode}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => update("mode", mode)}
                  className={cn(
                    "relative flex min-h-11 items-center justify-center gap-2 rounded-xl px-3 py-2 text-sm font-medium transition-colors",
                    active
                      ? "text-[var(--foreground)]"
                      : "text-[var(--text-muted)] hover:text-[var(--text-secondary)]",
                  )}
                >
                  {active && (
                    <motion.span
                      layoutId="mode-pill"
                      aria-hidden="true"
                      className="absolute inset-0 rounded-xl border border-white/[0.12] bg-white/[0.09]"
                      transition={
                        reduced
                          ? { duration: 0 }
                          : { type: "spring", stiffness: 500, damping: 40 }
                      }
                    />
                  )}
                  <span className="relative flex items-center gap-2">
                    {mode === "audio" ? <MusicIcon size={16} /> : <VideoIcon size={16} />}
                    {mode === "audio" ? "Audio" : "Video"}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <AnimatePresence mode="wait" initial={false}>
          {form.mode === "audio" ? (
            <motion.div
              key="audio"
              initial={reduced ? false : { opacity: 0, y: -6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={reduced ? undefined : { opacity: 0, y: -6 }}
              transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
              className="grid grid-cols-1 gap-4 sm:grid-cols-2"
            >
              <div className="space-y-1.5">
                <label htmlFor="audio_format" className={labelClass}>
                  Formato
                </label>
                <select
                  id="audio_format"
                  name="audio_format"
                  className="select w-full"
                  value={form.audio_format}
                  onChange={(event) =>
                    update("audio_format", event.target.value as AudioFormat)
                  }
                >
                  {AUDIO_FORMATS.map((format) => (
                    <option key={format} value={format}>
                      {format.toUpperCase()}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <label htmlFor="audio_quality" className={labelClass}>
                  Calidad
                </label>
                <select
                  id="audio_quality"
                  name="audio_quality"
                  className="select w-full"
                  value={form.audio_quality}
                  onChange={(event) => update("audio_quality", event.target.value)}
                >
                  {AUDIO_QUALITIES.map((quality) => (
                    <option key={quality} value={quality}>
                      {quality} kbps
                    </option>
                  ))}
                </select>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="video"
              initial={reduced ? false : { opacity: 0, y: -6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={reduced ? undefined : { opacity: 0, y: -6 }}
              transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
              className="space-y-1.5"
            >
              <label htmlFor="video_quality" className={labelClass}>
                Calidad máxima
              </label>
              <select
                id="video_quality"
                name="video_quality"
                className="select max-w-xs w-full"
                value={form.video_quality}
                onChange={(event) =>
                  update("video_quality", event.target.value as VideoQuality)
                }
              >
                {VIDEO_QUALITIES.map((quality) => (
                  <option key={quality} value={quality}>
                    {quality === "best" ? "Mejor calidad disponible" : `${quality}p`}
                  </option>
                ))}
              </select>
            </motion.div>
          )}
        </AnimatePresence>

        <div className="space-y-1.5">
          <label htmlFor="folder" className={labelClass}>
            Subcarpeta <span className="text-[var(--text-muted)]">(opcional)</span>
          </label>
          <input
            id="folder"
            name="folder"
            type="text"
            value={form.folder}
            placeholder="ej. cumbias, ost-pelicula, mi-playlist…"
            onChange={(event) => update("folder", event.target.value)}
            className="w-full"
          />
          <p className="text-[11px] text-[var(--text-muted)]">
            Se crea dentro de la carpeta de descargas. Solo letras, números,
            espacios, guiones y puntos.
          </p>
        </div>

        <button
          type="submit"
          disabled={isSubmitting || urls.length === 0}
          className="press inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-2xl bg-[var(--primary)] px-6 py-3.5 text-base font-semibold text-[#0b0d11] transition-all duration-300 hover:-translate-y-1 hover:bg-[var(--primary-hover)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white/50 disabled:pointer-events-none disabled:opacity-50"
        >
          {isSubmitting ? (
            <>
              <SpinnerIcon size={20} />
              Encolando…
            </>
          ) : (
            <>
              <DownloadIcon size={20} />
              Descargar
            </>
          )}
        </button>
      </div>
    </form>
  );
}
