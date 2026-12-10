import { useCallback, useMemo, type ReactNode } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { api } from "../services/api";
import type { Job } from "../types/api";
import { breakdownLabel, countJobs } from "../lib/jobs";
import { pluralize } from "../lib/text";
import { cn } from "../lib/utils";
import { useToast } from "../hooks/useToast";
import { JobItem } from "./JobItem";
import {
  AlertIcon,
  CheckIcon,
  ClockIcon,
  PlaylistIcon,
  SpinnerIcon,
  TrashIcon,
} from "./icons";

interface QueueProps {
  jobs: Job[];
}

export function Queue({ jobs }: QueueProps) {
  const { showToast } = useToast();
  const counts = countJobs(jobs);
  const summary = useMemo(() => breakdownLabel(jobs), [jobs]);
  const queuedIds = useMemo(
    () => jobs.filter((job) => job.status === "queued").map((job) => job.id),
    [jobs],
  );

  const handleCancel = useCallback(
    async (id: string) => {
      try {
        await api.cancelJob(id);
        showToast("info", "Descarga cancelada");
      } catch {
        showToast("error", "No se pudo cancelar la descarga");
      }
    },
    [showToast],
  );

  const handleRetry = useCallback(
    async (id: string) => {
      try {
        await api.retryJob(id);
        showToast("success", "Reintentando la descarga");
      } catch {
        showToast("error", "No se pudo reintentar la descarga");
      }
    },
    [showToast],
  );

  const handleClear = useCallback(async () => {
    try {
      const result = await api.clearFinished();
      showToast(
        "success",
        pluralize(result.cleared, "elemento eliminado", "elementos eliminados"),
      );
    } catch {
      showToast("error", "No se pudo limpiar la cola");
    }
  }, [showToast]);

  if (jobs.length === 0) {
    return (
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
        className="glass mx-auto max-w-md rounded-[var(--radius-card)] px-8 py-12 text-center"
      >
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-[var(--glass-border)] bg-[var(--plate)] text-[var(--text-muted)]">
          <PlaylistIcon size={24} />
        </div>
        <h2 className="text-lg text-[var(--foreground)]">Tu cola está vacía</h2>
        <p className="mt-1 text-sm font-light text-[var(--text-secondary)]">
          Pega enlaces de YouTube o YouTube Music arriba para empezar a descargar.
        </p>
      </motion.section>
    );
  }

  const finished = counts.completed + counts.error + counts.cancelled;

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      className="space-y-4"
    >
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-lg text-[var(--foreground)]">Cola de descargas</h2>
            {counts.active > 0 && (
              <CountChip tone="active" icon={<SpinnerIcon size={12} />}>
                {pluralize(counts.active, "activa", "activas")}
              </CountChip>
            )}
            {counts.completed > 0 && (
              <CountChip tone="success" icon={<CheckIcon size={12} />}>
                {pluralize(counts.completed, "listo", "listos")}
              </CountChip>
            )}
            {counts.error > 0 && (
              <CountChip tone="danger" icon={<AlertIcon size={12} />}>
                {counts.error === 1 ? "1 error" : `${counts.error} errores`}
              </CountChip>
            )}
            {counts.queued > 0 && (
              <CountChip tone="neutral" icon={<ClockIcon size={12} />}>
                {counts.queued === 1 ? "1 en cola" : `${counts.queued} en cola`}
              </CountChip>
            )}
          </div>
          <p className="mt-0.5 font-mono text-[11px] text-[var(--text-muted)]">{summary}</p>
        </div>

        <button
          type="button"
          onClick={handleClear}
          disabled={finished === 0}
          className="press glass-chip inline-flex min-h-11 items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs text-[var(--text-secondary)] transition-colors hover:text-[var(--foreground)] disabled:pointer-events-none disabled:opacity-40"
        >
          <TrashIcon size={14} />
          Limpiar terminadas
        </button>
      </div>

      <motion.ul layout className="space-y-2.5">
        <AnimatePresence initial={false}>
          {jobs.map((job) => {
            const index = queuedIds.indexOf(job.id);
            return (
              <JobItem
                key={job.id}
                job={job}
                queuedIndex={index >= 0 ? index : undefined}
                onCancel={handleCancel}
                onRetry={handleRetry}
              />
            );
          })}
        </AnimatePresence>
      </motion.ul>
    </motion.section>
  );
}

function CountChip({
  tone,
  icon,
  children,
}: {
  tone: "active" | "success" | "danger" | "neutral";
  icon: ReactNode;
  children: ReactNode;
}) {
  const tones = {
    active: "text-[var(--primary)] border-white/15 bg-white/[0.06]",
    success:
      "text-success border-success/25 bg-success-bg",
    danger: "text-danger border-danger/25 bg-danger-bg",
    neutral: "text-[var(--text-secondary)] border-white/10 bg-white/[0.04]",
  } as const;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] tracking-wide",
        tones[tone],
      )}
    >
      {icon}
      {children}
    </span>
  );
}
