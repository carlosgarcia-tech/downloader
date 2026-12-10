import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import type { Job, SongProgress } from "../types/api";
import { formatEta, formatPercent, formatSpeed } from "../lib/format";
import { canCancel, isActiveStatus, isRetryable, statusLabel } from "../lib/status";
import { cn } from "../lib/utils";
import { ProgressBar } from "./ProgressBar";
import { StatusBadge } from "./StatusBadge";
import {
  BanIcon,
  CheckIcon,
  ChevronDownIcon,
  ClockIcon,
  DownloadIcon,
  MusicIcon,
  PlaylistIcon,
  RetryIcon,
  SpinnerIcon,
  VideoIcon,
  XCircleIcon,
  XIcon,
} from "./icons";

interface JobItemProps {
  job: Job;
  onCancel: (id: string) => void;
  onRetry: (id: string) => void;
  queuedIndex?: number;
}

const actionClass =
  "press inline-flex h-11 w-11 items-center justify-center rounded-xl text-[var(--text-secondary)] transition-colors hover:bg-white/[0.08] hover:text-[var(--foreground)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white/40";

export function JobItem({ job, onCancel, onRetry, queuedIndex }: JobItemProps) {
  const [expanded, setExpanded] = useState(false);

  const active = isActiveStatus(job.status);
  const completed = job.status === "completed";
  const failed = job.status === "error";
  const progress = Math.max(0, Math.min(100, job.progress || 0));
  const title = job.current_title || job.playlist_title || job.url;
  const songs = job.songs ?? [];
  const canExpand = job.is_playlist && songs.length > 0;
  const hasOutput = Boolean(job.output_files?.length || job.output_path);

  return (
    <motion.li
      layout
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
      className={cn(
        "glass rounded-2xl p-4 transition-colors sm:p-5",
        active && "border-white/[0.14]",
      )}
    >
      <div className="flex items-start gap-3 sm:gap-4">
        <div className="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-[var(--glass-border)] bg-[var(--plate)]">
          {job.thumbnail ? (
            <img
              src={job.thumbnail}
              alt=""
              loading="lazy"
              className={cn(
                "h-full w-full object-cover",
                completed && "opacity-80 grayscale",
              )}
            />
          ) : (
            <span className="text-[var(--text-muted)]">
              {job.mode === "audio" ? <MusicIcon size={20} /> : <VideoIcon size={20} />}
            </span>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-start gap-2">
            <div className="min-w-0 flex-1">
              <h3 className="truncate text-sm font-medium text-[var(--foreground)]">
                {title}
              </h3>
              <p className="mt-0.5 truncate font-mono text-[11px] text-[var(--text-muted)]">
                {job.url}
              </p>

              <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1.5">
                <StatusBadge status={job.status} queuedIndex={queuedIndex} />
                {job.is_playlist && job.playlist_title && (
                  <span className="inline-flex max-w-[16rem] items-center gap-1 truncate font-mono text-[11px] text-[var(--text-secondary)]">
                    <PlaylistIcon size={12} />
                    <span className="truncate">{job.playlist_title}</span>
                  </span>
                )}
                {job.item_index && job.item_count && (
                  <span className="font-mono text-[11px] text-[var(--text-muted)]">
                    Pista {job.item_index}/{job.item_count}
                  </span>
                )}
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-0.5">
              {canCancel(job.status) && (
                <button
                  type="button"
                  onClick={() => onCancel(job.id)}
                  className={cn(actionClass, "hover:text-[var(--danger)]")}
                  aria-label="Cancelar descarga"
                >
                  <XIcon size={16} />
                </button>
              )}
              {isRetryable(job.status) && (
                <button
                  type="button"
                  onClick={() => onRetry(job.id)}
                  className={actionClass}
                  aria-label="Reintentar descarga"
                >
                  <RetryIcon size={16} />
                </button>
              )}
              {completed && hasOutput && (
                <a
                  href={`/api/jobs/${job.id}/download`}
                  className={actionClass}
                  aria-label={job.output_files?.length ? "Descargar ZIP" : "Descargar archivo"}
                >
                  <DownloadIcon size={16} />
                </a>
              )}
              {canExpand && (
                <button
                  type="button"
                  onClick={() => setExpanded((current) => !current)}
                  className={cn(actionClass, "w-auto gap-1 px-2.5 text-xs")}
                  aria-expanded={expanded}
                >
                  <span>{expanded ? "Ocultar" : "Pistas"}</span>
                  <ChevronDownIcon
                    size={14}
                    className={cn("transition-transform", expanded && "rotate-180")}
                  />
                </button>
              )}
            </div>
          </div>

          {(progress > 0 || active || completed) && (
            <div className="mt-3">
              <div className="flex items-center gap-3">
                <ProgressBar
                  value={progress}
                  active={active}
                  done={completed}
                  className="flex-1"
                />
                <span
                  className={cn(
                    "w-10 text-right font-mono text-[11px]",
                    completed ? "text-[var(--success)]" : "text-[var(--text-secondary)]",
                  )}
                >
                  {progress > 0 ? formatPercent(progress) : "—"}
                </span>
              </div>

              {(job.speed || job.eta) && (
                <div className="mt-1.5 flex items-center gap-3 font-mono text-[11px] text-[var(--text-muted)]">
                  {job.speed ? <span>{formatSpeed(job.speed)}</span> : null}
                  {job.eta ? (
                    <span className="inline-flex items-center gap-1">
                      <ClockIcon size={11} />
                      ETA {formatEta(job.eta)}
                    </span>
                  ) : null}
                </div>
              )}
            </div>
          )}

          <AnimatePresence>
            {failed && job.error && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="mt-3 overflow-hidden"
              >
                <div className="flex items-start gap-2 rounded-xl border border-danger/25 bg-danger-bg px-3 py-2.5">
                  <XCircleIcon size={15} className="mt-0.5 shrink-0 text-[var(--danger)]" />
                  <p className="min-w-0 flex-1 break-words font-mono text-[11px] text-[var(--danger)]">
                    {job.error}
                  </p>
                  <button
                    type="button"
                    onClick={() => onRetry(job.id)}
                    className="press shrink-0 rounded-lg px-2 py-1 text-[11px] font-medium text-[var(--danger)] transition-colors hover:bg-[var(--danger-bg)]"
                  >
                    Reintentar
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      <AnimatePresence>
        {canExpand && expanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
            className="overflow-hidden"
          >
            <div className="mt-4 border-t border-[var(--glass-border)] pt-3">
              <p className="mb-2 font-mono text-[10px] uppercase tracking-[0.15em] text-[var(--text-muted)]">
                {songs.length} pistas
              </p>
              <ul className="max-h-80 space-y-0.5 overflow-y-auto overscroll-contain pr-1">
                {songs.map((song) => (
                  <SongRow key={`${job.id}-${song.index}`} song={song} />
                ))}
              </ul>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.li>
  );
}

function SongStatusIcon({ status }: { status: string }) {
  if (status === "completed") {
    return <CheckIcon size={13} className="text-[var(--success)]" />;
  }
  if (status === "error") {
    return <XCircleIcon size={13} className="text-[var(--danger)]" />;
  }
  if (status === "cancelled") {
    return <BanIcon size={13} className="text-[var(--text-muted)]" />;
  }
  if (isActiveStatus(status)) {
    return <SpinnerIcon size={13} className="text-[var(--primary)]" />;
  }
  return <ClockIcon size={13} className="text-[var(--text-muted)]" />;
}

function SongRow({ song }: { song: SongProgress }) {
  const active = isActiveStatus(song.status);
  const completed = song.status === "completed";
  const progress = Math.max(0, Math.min(100, song.progress || 0));

  return (
    <li className="cv-auto flex items-center gap-2.5 rounded-lg px-1.5 py-2 transition-colors hover:bg-white/[0.04]">
      <span className="w-6 shrink-0 text-right font-mono text-[10px] text-[var(--text-muted)]">
        {song.index}
      </span>
      <span className="flex w-4 shrink-0 items-center justify-center">
        <SongStatusIcon status={song.status} />
      </span>
      <div className="min-w-0 flex-1">
        <p className="truncate text-xs text-[var(--text-soft)]">
          {song.title || `Pista ${song.index}`}
        </p>
        {active && (
          <p className="font-mono text-[10px] text-[var(--text-muted)]">
            {song.speed ? formatSpeed(song.speed) : statusLabel(song.status)}
            {song.eta ? ` · ETA ${formatEta(song.eta)}` : ""}
          </p>
        )}
      </div>
      <div className="flex w-24 shrink-0 items-center gap-2">
        <ProgressBar
          thin
          value={progress}
          active={active}
          done={completed}
          className="flex-1"
        />
        <span className="w-8 text-right font-mono text-[10px] text-[var(--text-muted)]">
          {progress > 0 ? formatPercent(progress) : ""}
        </span>
      </div>
    </li>
  );
}
