"use client";

import { Activity, RefreshCw, ShieldCheck, ShieldAlert, Radio } from "lucide-react";
import { Badge, StatusDot } from "@/components/ui/primitives";
import { cn } from "@/lib/utils";
import type { SystemHealth } from "@/types";

type WsStatus = "connecting" | "open" | "closed";

export function Header({
  health,
  wsStatus,
  demo,
  onRescan,
  rescanning,
}: {
  health: SystemHealth | null;
  wsStatus: WsStatus;
  demo: boolean;
  onRescan: () => void;
  rescanning: boolean;
}) {
  const wsTone = wsStatus === "open" ? "normal" : wsStatus === "connecting" ? "throttled" : "cut";
  const wsLabel = demo ? "Demo mode" : wsStatus === "open" ? "Live" : wsStatus === "connecting" ? "Connecting" : "Offline";

  return (
    <header className="sticky top-0 z-20 border-b border-border/60 bg-background/70 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-3.5">
        <div className="flex items-center gap-3">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-accent/15 text-accent ring-1 ring-accent/30">
            <Radio className="h-5 w-5" strokeWidth={2} />
          </span>
          <div>
            <h1 className="text-base font-semibold leading-tight tracking-tight">
              Net<span className="text-accent">Watch</span>
            </h1>
            <p className="font-mono text-[11px] text-muted-fg">
              {health?.interface?.subnet ?? "local network"} · v{health?.version ?? "0.1.0"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Badge tone={health?.control_enabled ? "cut" : "normal"}>
            {health?.control_enabled ? (
              <ShieldAlert className="h-3.5 w-3.5" />
            ) : (
              <ShieldCheck className="h-3.5 w-3.5" />
            )}
            {health?.control_enabled ? "Control armed" : "Monitor only"}
          </Badge>

          <Badge tone={wsTone}>
            <StatusDot tone={wsTone} pulse={wsStatus === "open"} />
            {wsLabel}
          </Badge>

          <button
            type="button"
            onClick={onRescan}
            disabled={rescanning}
            className={cn(
              "inline-flex items-center gap-2 rounded-full bg-muted/60 px-3.5 py-1.5 text-sm font-medium ring-1 ring-border transition hover:bg-muted hover:ring-border-strong disabled:opacity-50",
            )}
          >
            <RefreshCw className={cn("h-4 w-4", rescanning && "animate-spin")} />
            Rescan
          </button>
        </div>
      </div>
    </header>
  );
}

export function StatHeader({ icon: Icon, label, value }: { icon: typeof Activity; label: string; value: string }) {
  return (
    <div className="flex items-center gap-2 text-muted-fg">
      <Icon className="h-4 w-4" />
      <span className="text-xs">{label}</span>
      <span className="ml-auto font-mono text-sm text-foreground">{value}</span>
    </div>
  );
}
