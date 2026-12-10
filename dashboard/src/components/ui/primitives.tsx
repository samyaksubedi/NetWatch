import { cn } from "@/lib/utils";
import type { ComponentProps } from "react";

export function GlassCard({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      className={cn("glass rounded-[var(--radius)]", className)}
      {...props}
    />
  );
}

type Tone = "normal" | "throttled" | "cut" | "self" | "gateway" | "muted";

const TONE: Record<Tone, string> = {
  normal: "text-status-normal bg-status-normal/10 ring-status-normal/25",
  throttled: "text-status-throttled bg-status-throttled/10 ring-status-throttled/25",
  cut: "text-status-cut bg-status-cut/10 ring-status-cut/25",
  self: "text-status-self bg-status-self/10 ring-status-self/25",
  gateway: "text-status-gateway bg-status-gateway/10 ring-status-gateway/25",
  muted: "text-muted-fg bg-muted/40 ring-border",
};

export function Badge({
  tone = "muted",
  className,
  children,
}: {
  tone?: Tone;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset",
        TONE[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

export function StatusDot({ tone = "muted", pulse = false }: { tone?: Tone; pulse?: boolean }) {
  const color: Record<Tone, string> = {
    normal: "text-status-normal",
    throttled: "text-status-throttled",
    cut: "text-status-cut",
    self: "text-status-self",
    gateway: "text-status-gateway",
    muted: "text-muted-fg",
  };
  return (
    <span
      className={cn(
        "inline-block h-2 w-2 rounded-full bg-current",
        color[tone],
        pulse && "pulse-dot",
      )}
      aria-hidden
    />
  );
}

/** Lightweight inline SVG sparkline — no chart lib needed for tiny series. */
export function Sparkline({
  data,
  className,
  stroke = "var(--color-accent)",
  height = 36,
}: {
  data: number[];
  className?: string;
  stroke?: string;
  height?: number;
}) {
  const w = 120;
  const max = Math.max(...data, 1);
  const min = Math.min(...data, 0);
  const span = max - min || 1;
  const step = w / (data.length - 1 || 1);
  const points = data
    .map((v, i) => `${i * step},${height - ((v - min) / span) * (height - 4) - 2}`)
    .join(" ");
  return (
    <svg
      viewBox={`0 0 ${w} ${height}`}
      className={cn("w-full", className)}
      preserveAspectRatio="none"
      role="img"
      aria-label="throughput trend"
    >
      <polyline
        points={points}
        fill="none"
        stroke={stroke}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}
