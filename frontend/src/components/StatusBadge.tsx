import { cn } from "../lib/utils";
import { statusLabel, statusTone, type StatusTone } from "../lib/status";

const TONE_CLASSES: Record<StatusTone, string> = {
  neutral: "border-white/10 bg-white/[0.05] text-[var(--text-soft)]",
  active: "border-white/20 bg-white/[0.08] text-[var(--primary)]",
  success:
    "border-success/25 bg-success-bg text-success",
  warning:
    "border-warning/25 bg-warning-bg text-warning",
  danger:
    "border-danger/25 bg-danger-bg text-danger",
};

interface StatusBadgeProps {
  status: string;
  queuedIndex?: number;
  className?: string;
}

export function StatusBadge({ status, queuedIndex, className }: StatusBadgeProps) {
  const label =
    status === "queued" && queuedIndex !== undefined
      ? `En cola · #${queuedIndex + 1}`
      : statusLabel(status);

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 font-mono text-[11px] tracking-wide",
        TONE_CLASSES[statusTone(status)],
        className,
      )}
    >
      {label}
    </span>
  );
}
