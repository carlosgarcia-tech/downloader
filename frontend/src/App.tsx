import { useCallback, useEffect, useMemo, useState } from "react";
import { motion, useReducedMotion, type MotionProps } from "framer-motion";
import { api } from "./services/api";
import type { Job } from "./types/api";
import { findPreviewJob } from "./lib/jobs";
import { cn } from "./lib/utils";
import { Form } from "./components/Form";
import { Queue } from "./components/Queue";
import { PlaylistPreview } from "./components/PlaylistPreview";
import { RetryIcon } from "./components/icons";
import { ToastProvider, useToast } from "./hooks/useToast";
import { useWebSocket, type ConnectionState } from "./hooks/useWebSocket";

function AppContent() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const { showToast } = useToast();
  const reduced = Boolean(useReducedMotion());

  const fetchJobs = useCallback(async () => {
    try {
      setJobs(await api.listJobs());
    } catch {
      showToast("error", "No se pudo cargar la cola");
    }
  }, [showToast]);

  useEffect(() => {
    void fetchJobs();
  }, [fetchJobs]);

  const { connectionState, reconnect } = useWebSocket({ onJobsUpdate: setJobs });
  const previewJob = useMemo(() => findPreviewJob(jobs), [jobs]);

  const reveal = useCallback(
    (delay = 0): MotionProps =>
      reduced
        ? {}
        : {
            initial: { opacity: 0, y: 16 },
            animate: { opacity: 1, y: 0 },
            transition: {
              duration: 0.5,
              delay,
              ease: [0.16, 1, 0.3, 1],
            },
          },
    [reduced],
  );

  return (
    <div className="relative min-h-screen">
      <div className="liquid-bg" aria-hidden="true">
        <div className="blob blob-1" />
        <div className="blob blob-2" />
        <div className="blob blob-3" />
      </div>

      <header className="sticky top-4 z-50 px-4 sm:px-6 lg:px-8">
        <nav className="glass-nav mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 rounded-2xl px-4 sm:px-6">
          <a href="/" className="group flex items-center gap-3">
            <img
              src="/logo-icon.png"
              alt=""
              className="h-9 w-9 rounded-xl object-cover mix-blend-screen transition-transform duration-300 group-hover:scale-105"
            />
            <span className="leading-tight">
              <span className="block font-mono text-[10px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
                GZWave
              </span>
              <span className="block text-sm font-semibold text-[var(--foreground)]">
                Downloader
              </span>
            </span>
          </a>

          <ConnectionStatus state={connectionState} onReconnect={reconnect} />
        </nav>
      </header>

      <main className="relative z-10 mx-auto max-w-7xl px-4 pb-16 pt-6 sm:px-6 lg:px-8">
        <motion.section
          {...reveal()}
          className="glass panel mx-auto max-w-4xl px-6 py-12 text-center sm:px-10 sm:py-16"
        >
          <p className="eyebrow">YouTube · YouTube Music</p>
          <h1 className="headline-gradient mt-4 text-5xl font-extrabold tracking-tight md:text-7xl">
            Descarga. Convierte. Disfruta.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base font-light text-[var(--text-secondary)] md:text-lg">
            Pega uno o varios enlaces y GZWave detecta canciones, videos,
            álbumes y playlists completas. Audio en MP3, M4A o FLAC, video hasta
            4K, con progreso en vivo.
          </p>
        </motion.section>

        <div className="mt-8 grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
          <div
            className={cn(
              "space-y-6",
              previewJob ? "lg:col-span-7" : "lg:col-span-12",
            )}
          >
            <motion.div {...reveal(0.08)}>
              <Form onCreated={fetchJobs} />
            </motion.div>
            <Queue jobs={jobs} />
          </div>

          {previewJob && (
            <aside className="lg:sticky lg:top-24 lg:col-span-5">
              <PlaylistPreview job={previewJob} />
            </aside>
          )}
        </div>

        <footer className="glass-nav mx-auto mt-12 flex max-w-7xl flex-col items-center justify-between gap-2 rounded-2xl px-6 py-5 text-xs text-[var(--text-muted)] sm:flex-row">
          <span>GZWave · descargas locales con yt-dlp</span>
          <span className="font-mono uppercase tracking-wider">
            FastAPI · React · FFmpeg
          </span>
        </footer>
      </main>
    </div>
  );
}

const CONNECTION_LABELS: Record<ConnectionState, string> = {
  connecting: "Conectando",
  connected: "En vivo",
  reconnecting: "Reconectando",
  disconnected: "Sin conexión",
};

function ConnectionStatus({
  state,
  onReconnect,
}: {
  state: ConnectionState;
  onReconnect: () => void;
}) {
  return (
    <div className="glass-chip flex items-center gap-2 rounded-full px-3 py-1.5">
      <span className={cn("status-dot", state)} aria-hidden="true" />
      <span className="font-mono text-[11px] text-[var(--text-secondary)]">
        {CONNECTION_LABELS[state]}
      </span>
      {(state === "reconnecting" || state === "disconnected") && (
        <button
          type="button"
          onClick={onReconnect}
          className="press ml-1 inline-flex items-center gap-1 rounded-full px-1.5 py-0.5 text-[10px] text-[var(--text-secondary)] transition-colors hover:text-[var(--foreground)]"
        >
          <RetryIcon size={11} />
          Reintentar
        </button>
      )}
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AppContent />
    </ToastProvider>
  );
}
