import { cn } from "../lib/utils";

interface ProgressBarProps {
  value: number;
  active?: boolean;
  done?: boolean;
  thin?: boolean;
  className?: string;
}

export function ProgressBar({
  value,
  active = false,
  done = false,
  thin = false,
  className,
}: ProgressBarProps) {
  const percent = Math.max(0, Math.min(100, value));
  const indeterminate = active && percent <= 0;

  return (
    <div
      className={cn(
        "relative w-full overflow-hidden rounded-full bg-white/[0.06]",
        thin ? "h-1" : "h-2",
        className,
      )}
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={indeterminate ? undefined : Math.round(percent)}
    >
      {indeterminate ? (
        <div className="progress-fill-indeterminate absolute inset-0" />
      ) : (
        <div
          className={cn(
            "progress-fill",
            done && "progress-fill-done",
            active && "progress-fill-active",
          )}
          style={{ width: `${percent}%` }}
        />
      )}
    </div>
  );
}
