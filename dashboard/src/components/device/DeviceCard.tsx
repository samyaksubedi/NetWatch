"use client";

import { useMemo } from "react";
import { Badge, GlassCard, Sparkline, StatusDot } from "@/components/ui/primitives";
import { DeviceIcon } from "@/components/device/DeviceIcon";
import { ROLE_LABEL, STATE_LABEL, STATE_TONE } from "@/lib/device-ui";
import { mockThroughput } from "@/lib/mock";
import { cn, deviceLabel, relativeTime } from "@/lib/utils";
import type { Device } from "@/types";

export function DeviceCard({
  device,
  seed,
  active,
  onSelect,
}: {
  device: Device;
  seed: number;
  active: boolean;
  onSelect: (id: string) => void;
}) {
  // Cosmetic throughput sparkline, stable per card (no real per-device
  // byte counters yet — see docs/PLAN.md step 6).
  const trend = useMemo(() => mockThroughput(seed), [seed]);
  const tone =
    device.role === "self" ? "self" : device.role === "gateway" ? "gateway" : STATE_TONE[device.state];
  const sparkColor =
    device.state === "cut"
      ? "var(--color-status-cut)"
      : device.state === "throttled"
        ? "var(--color-status-throttled)"
        : "var(--color-accent)";

  return (
    <GlassCard
      className={cn(
        "glass-hover group cursor-pointer p-4",
        active && "ring-2 ring-[var(--color-ring)]",
        !device.is_online && "opacity-60",
      )}
    >
      <button
        type="button"
        onClick={() => onSelect(device.id)}
        className="flex w-full flex-col gap-3 text-left"
        aria-pressed={active}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-muted/60 text-foreground">
              <DeviceIcon device={device} className="h-5 w-5" />
            </span>
            <div className="min-w-0">
              <p className="truncate font-medium">{deviceLabel(device)}</p>
              <p className="truncate font-mono text-xs text-muted-fg">{device.ip}</p>
            </div>
          </div>
          <Badge tone={tone}>
            <StatusDot tone={tone} pulse={device.is_online && device.state === "normal"} />
            {device.role === "device" ? STATE_LABEL[device.state] : ROLE_LABEL[device.role]}
          </Badge>
        </div>

        <div className="flex items-end justify-between gap-3">
          <div className="text-xs text-muted-fg">
            <span className="text-muted-fg/70">{device.vendor ?? "Unknown vendor"}</span>
            <br />
            seen {relativeTime(device.last_seen)}
          </div>
          <div className="w-28">
            <Sparkline data={trend} stroke={sparkColor} />
          </div>
        </div>

        {device.state === "throttled" && (
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
            <div
              className="h-full rounded-full bg-status-throttled transition-all"
              style={{ width: `${device.throttle_pct}%` }}
            />
          </div>
        )}
      </button>
    </GlassCard>
  );
}
