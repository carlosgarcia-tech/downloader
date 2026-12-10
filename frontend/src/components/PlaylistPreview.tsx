import type { Job } from "../types/api";
import { formatEta, formatPercent, formatSpeed } from "../lib/format";
import { isActiveStatus, statusLabel } from "../lib/status";
import { pluralize } from "../lib/text";
import { cn } from "../lib/utils";
import {
  BanIcon,
  CheckIcon,
  ClockIcon,
  MusicIcon,
  PlaylistIcon,
  SpinnerIcon,
  XCircleIcon,
} from "./icons";

interface PlaylistPreviewProps {
  job: Job;
}

export function PlaylistPreview({ job }: PlaylistPreviewProps) {
  const songs = job.songs ?? [];
  const done = songs.filter((song) => song.status === "completed").length;
  const active = songs.filter((song) => isActiveStatus(song.status)).length;

  return (
    <div className="glass overflow-hidden rounded-[var(--radius-card)]">
      <div className="relative h-44 overflow-hidden bg-[var(--plate)]">
        {job.thumbnail ? (
          <img
            src={job.thumbnail}
            alt=""
            className="h-full w-full object-cover opacity-85"
          />
        ) : (
          <div className="flex h-full items-center justify-center text-[var(--text-muted)]">
            <PlaylistIcon size={40} />
          </div>
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-surface via-surface/50 to-transparent" />
        <div className="absolute inset-x-0 bottom-0 p-4">
          <p className="eyebrow">Playlist</p>
          <h2 className="mt-1 line-clamp-2 text-lg text-[var(--foreground)]">
            {job.playlist_title || job.current_title || "Playlist"}
          </h2>
          <p className="mt-1 font-mono text-[11px] text-[var(--text-secondary)]">
            {pluralize(songs.length, "pista", "pistas")}
            {done > 0 ? ` · ${done} listas` : ""}
            {active > 0 ? ` · ${active} activas` : ""}
          </p>
        </div>
      </div>

      <ul className="max-h-[30rem] overflow-y-auto overscroll-contain py-1">
        {songs.map((song) => {
          const activeSong = isActiveStatus(song.status);
          const completed = song.status === "completed";
          const failed = song.status === "error";
          const cancelled = song.status === "cancelled";

          return (
            <li
              key={`${job.id}-${song.index}`}
              className="cv-auto flex items-center gap-3 px-4 py-2.5 transition-colors hover:bg-white/[0.04]"
            >
              <span className="w-6 shrink-0 text-right font-mono text-[10px] text-[var(--text-muted)]">
                {song.index}
              </span>
              <span className="flex w-4 shrink-0 items-center justify-center">
                {completed ? (
                  <CheckIcon size={13} className="text-[var(--success)]" />
                ) : failed ? (
                  <XCircleIcon size={13} className="text-[var(--danger)]" />
                ) : cancelled ? (
                  <BanIcon size={13} className="text-[var(--text-muted)]" />
                ) : activeSong ? (
                  <SpinnerIcon size={13} className="text-[var(--primary)]" />
                ) : (
                  <ClockIcon size={13} className="text-[var(--text-muted)]" />
                )}
              </span>

              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm text-[var(--text-soft)]">
                  {song.title || `Pista ${song.index}`}
                </span>
                {activeSong && (
                  <span className="block font-mono text-[10px] text-[var(--text-muted)]">
                    {song.speed ? formatSpeed(song.speed) : statusLabel(song.status)}
                    {song.eta ? ` · ETA ${formatEta(song.eta)}` : ""}
                  </span>
                )}
                {failed && song.error && (
                  <span className="block truncate font-mono text-[10px] text-[var(--danger)]">
                    {song.error}
                  </span>
                )}
              </span>

              <span
                className={cn(
                  "shrink-0 font-mono text-[11px]",
                  completed
                    ? "text-[var(--success)]"
                    : failed
                      ? "text-[var(--danger)]"
                      : activeSong
                        ? "text-[var(--primary)]"
                        : "text-[var(--text-muted)]",
                )}
              >
                {activeSong
                  ? formatPercent(song.progress || 0)
                  : completed
                    ? "✓"
                    : failed
                      ? "Error"
                      : statusLabel(song.status)}
              </span>
            </li>
          );
        })}
      </ul>

      {songs.length === 0 && (
        <div className="flex flex-col items-center gap-2 px-6 py-10 text-center">
          <MusicIcon size={28} className="text-[var(--text-muted)]" />
          <p className="text-sm text-[var(--text-secondary)]">
            Resolviendo las pistas de la playlist…
          </p>
        </div>
      )}
    </div>
  );
}
