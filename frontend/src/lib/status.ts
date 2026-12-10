import type { JobStatus } from "../types/api";

export type StatusKey = JobStatus | "pending";

export type StatusTone = "neutral" | "active" | "success" | "warning" | "danger";

const ACTIVE_STATUSES: readonly string[] = ["starting", "downloading", "processing"];
const TERMINAL_STATUSES: readonly string[] = ["completed", "error", "cancelled"];

const STATUS_LABELS: Record<string, string> = {
  queued: "En cola",
  starting: "Iniciando",
  downloading: "Descargando",
  processing: "Procesando",
  completed: "Completado",
  error: "Error",
  cancelled: "Cancelado",
  pending: "En espera",
};

const STATUS_TONES: Record<string, StatusTone> = {
  queued: "neutral",
  pending: "neutral",
  starting: "active",
  downloading: "active",
  processing: "warning",
  completed: "success",
  error: "danger",
  cancelled: "neutral",
};

export function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status;
}

export function statusTone(status: string): StatusTone {
  return STATUS_TONES[status] ?? "neutral";
}

export function isActiveStatus(status: string): boolean {
  return ACTIVE_STATUSES.includes(status);
}

export function isTerminalStatus(status: string): boolean {
  return TERMINAL_STATUSES.includes(status);
}

export function canCancel(status: string): boolean {
  return ["queued", ...ACTIVE_STATUSES].includes(status);
}

export function isRetryable(status: string): boolean {
  return status === "error" || status === "cancelled";
}
