import type { Job } from "../types/api";
import { isActiveStatus } from "./status";
import { pluralize } from "./text";

export interface JobCounts {
  total: number;
  queued: number;
  active: number;
  completed: number;
  error: number;
  cancelled: number;
}

export function countJobs(jobs: Job[]): JobCounts {
  const counts: JobCounts = {
    total: jobs.length,
    queued: 0,
    active: 0,
    completed: 0,
    error: 0,
    cancelled: 0,
  };

  for (const job of jobs) {
    if (job.status === "queued") counts.queued += 1;
    else if (isActiveStatus(job.status)) counts.active += 1;
    else if (job.status === "completed") counts.completed += 1;
    else if (job.status === "error") counts.error += 1;
    else if (job.status === "cancelled") counts.cancelled += 1;
  }

  return counts;
}

/** Human summary of the queue contents, e.g. `"2 canciones · 1 video"`. */
export function breakdownLabel(jobs: Job[]): string {
  const audio = jobs.filter((job) => job.mode === "audio").length;
  const video = jobs.filter((job) => job.mode === "video").length;
  const parts: string[] = [];

  if (audio > 0) parts.push(pluralize(audio, "canción", "canciones"));
  if (video > 0) parts.push(pluralize(video, "video", "videos"));

  return parts.join(" · ") || pluralize(jobs.length, "elemento");
}

/** Pick the playlist worth previewing: first active one, else the newest. */
export function findPreviewJob(jobs: Job[]): Job | null {
  const playlists = jobs.filter(
    (job) => job.is_playlist && job.songs && job.songs.length > 0,
  );

  return (
    playlists.find((job) => isActiveStatus(job.status) || job.status === "queued") ??
    playlists[0] ??
    null
  );
}
