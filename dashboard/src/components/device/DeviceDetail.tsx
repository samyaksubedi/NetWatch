"use client";

import { useEffect, useMemo, useState } from "react";
import { Ban, Check, Pencil, Plus, Power, X, Gauge } from "lucide-react";
import { Badge, GlassCard, StatusDot } from "@/components/ui/primitives";
import { DeviceIcon } from "@/components/device/DeviceIcon";
import { ActivityFeed } from "@/components/device/ActivityFeed";
import { ROLE_LABEL, STATE_LABEL, STATE_TONE } from "@/lib/device-ui";
import { cn, deviceLabel } from "@/lib/utils";
import { mockActivity } from "@/lib/mock";
import { api } from "@/lib/api";
import type { ActivityRecord, BlockedDomain, Device } from "@/types";

const QUICK_BLOCK = ["youtube.com", "instagram.com", "tiktok.com", "linkedin.com"];

export function DeviceDetail({
  device,
  demo,
  controlEnabled,
  liveActivity,
  onClose,
  onAction,
  onRelabel,
}: {
  device: Device;
  demo: boolean;
  controlEnabled: boolean;
  liveActivity: ActivityRecord[];
  onClose: () => void;
  onAction: (fn: () => Promise<unknown>, optimistic?: () => void) => void;
  onRelabel: (id: string, hostname: string) => void;
}) {
  const [fetched, setFetched] = useState<ActivityRecord[]>([]);
  const [blocks, setBlocks] = useState<BlockedDomain[]>([]);
  const [domain, setDomain] = useState("");
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState("");
  const controllable = device.role === "device";

  // Live fetch only; demo activity is derived below (no setState in effect).
  useEffect(() => {
    if (demo) return;
    let cancelled = false;
    api.activity(device.id).then((a) => !cancelled && setFetched(a)).catch(() => {});
    api.blocks(device.id).then((b) => !cancelled && setBlocks(b)).catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [device.id, demo]);

  const base = useMemo(
    () => (demo ? mockActivity(device.id) : fetched),
    [demo, device.id, fetched],
  );
  const merged = [...liveActivity.filter((a) => a.device_id === device.id), ...base].slice(0, 100);
  const tone = controllable ? STATE_TONE[device.state] : device.role === "self" ? "self" : "gateway";

  const addBlock = (d: string) => {
    const clean = d.trim().toLowerCase();
    if (!clean) return;
    setBlocks((b) => [...b, { domain: clean, created_at: new Date().toISOString() }]);
    setDomain("");
    if (!demo) onAction(() => api.block(device.id, clean));
  };
  const removeBlock = (d: string) => {
    setBlocks((b) => b.filter((x) => x.domain !== d));
    if (!demo) onAction(() => api.unblock(device.id, d));
  };

  return (
    <GlassCard className="flex h-full flex-col overflow-hidden">
      {/* header */}
      <div className="flex items-start justify-between gap-3 border-b border-border/50 p-5">
        <div className="flex items-center gap-3 min-w-0">
          <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-muted/60">
            <DeviceIcon device={device} className="h-5 w-5" />
          </span>
          <div className="min-w-0">
            {editing ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (name.trim()) onRelabel(device.id, name.trim());
                  setEditing(false);
                }}
                className="flex items-center gap-1.5"
              >
                <input
                  autoFocus
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="min-w-0 flex-1 rounded-md bg-muted/50 px-2 py-0.5 text-sm ring-1 ring-border outline-none focus:ring-[var(--color-ring)]"
                />
                <button type="submit" aria-label="Save name" className="text-accent">
                  <Check className="h-4 w-4" />
                </button>
              </form>
            ) : (
              <div className="flex items-center gap-1.5">
                <p className="truncate font-medium">{deviceLabel(device)}</p>
                <button
                  type="button"
                  onClick={() => {
                    setName(device.hostname ?? "");
                    setEditing(true);
                  }}
                  aria-label="Rename device"
                  className="text-muted-fg transition hover:text-foreground"
                >
                  <Pencil className="h-3.5 w-3.5" />
                </button>
              </div>
            )}
            <p className="truncate font-mono text-xs text-muted-fg">
              {device.ip} · {device.mac}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close device panel"
          className="rounded-lg p-1.5 text-muted-fg transition hover:bg-muted hover:text-foreground"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-5 overflow-y-auto p-5">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={tone}>
            <StatusDot tone={tone} pulse={device.state === "normal"} />
            {controllable ? STATE_LABEL[device.state] : ROLE_LABEL[device.role]}
          </Badge>
          {device.vendor && <Badge>{device.vendor}</Badge>}
        </div>

        {/* controls */}
        {controllable ? (
          <section className="space-y-4">
            {!controlEnabled && !demo && (
              <p className="rounded-lg bg-status-throttled/10 px-3 py-2 text-xs text-status-throttled ring-1 ring-status-throttled/20">
                Control is disabled on the engine. Set NETWATCH_ENABLE_CONTROL=true to arm actions.
              </p>
            )}

            <div className="grid grid-cols-2 gap-2">
              <ActionButton
                tone="cut"
                active={device.state === "cut"}
                icon={Power}
                label={device.state === "cut" ? "Restore" : "Cut off"}
                onClick={() =>
                  onAction(() =>
                    device.state === "cut" ? api.restore(device.id) : api.cutoff(device.id),
                  )
                }
              />
              <ActionButton
                tone="throttled"
                active={device.state === "throttled"}
                icon={Gauge}
                label="Throttle 50%"
                onClick={() => onAction(() => api.throttle(device.id, 50))}
              />
            </div>

            {/* throttle slider */}
            <div>
              <div className="mb-1.5 flex items-center justify-between text-xs text-muted-fg">
                <span>Bandwidth</span>
                <span className="font-mono text-foreground">{device.throttle_pct}%</span>
              </div>
              <input
                type="range"
                min={0}
                max={100}
                step={5}
                defaultValue={device.throttle_pct}
                onChange={(e) => onAction(() => api.throttle(device.id, Number(e.target.value)))}
                className="w-full accent-[var(--color-accent)]"
                aria-label="Bandwidth throttle percentage"
              />
            </div>
          </section>
        ) : (
          <p className="rounded-lg bg-muted/40 px-3 py-2 text-xs text-muted-fg">
            {device.role === "self"
              ? "This is the monitoring device — control actions don't apply."
              : "The gateway is protected from control actions."}
          </p>
        )}

        {/* blocklist */}
        {controllable && (
          <section className="space-y-2">
            <h3 className="flex items-center gap-2 text-sm font-medium">
              <Ban className="h-4 w-4 text-status-cut" /> Blocked domains
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {QUICK_BLOCK.map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => addBlock(d)}
                  disabled={blocks.some((b) => b.domain === d)}
                  className="rounded-full bg-muted/50 px-2.5 py-1 text-xs ring-1 ring-border transition hover:bg-muted disabled:opacity-40"
                >
                  + {d}
                </button>
              ))}
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                addBlock(domain);
              }}
              className="flex gap-2"
            >
              <input
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
                placeholder="custom-domain.com"
                className="min-w-0 flex-1 rounded-lg bg-muted/40 px-3 py-1.5 font-mono text-sm ring-1 ring-border outline-none placeholder:text-muted-fg/60 focus:ring-[var(--color-ring)]"
              />
              <button
                type="submit"
                className="grid place-items-center rounded-lg bg-accent px-3 text-accent-fg transition hover:brightness-110"
                aria-label="Add blocked domain"
              >
                <Plus className="h-4 w-4" />
              </button>
            </form>
            {blocks.length > 0 && (
              <ul className="space-y-1 pt-1">
                {blocks.map((b) => (
                  <li
                    key={b.domain}
                    className="flex items-center justify-between rounded-lg bg-muted/30 px-3 py-1.5 font-mono text-sm"
                  >
                    {b.domain}
                    <button
                      type="button"
                      onClick={() => removeBlock(b.domain)}
                      className="text-muted-fg hover:text-status-cut"
                      aria-label={`Unblock ${b.domain}`}
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {/* activity */}
        <section>
          <h3 className="mb-1 text-sm font-medium">Live activity</h3>
          <p className="mb-2 text-xs text-muted-fg">
            Hostnames seen on the wire (DNS + TLS SNI), shown exactly as captured.
          </p>
          <ActivityFeed records={merged} />
        </section>
      </div>
    </GlassCard>
  );
}

function ActionButton({
  icon: Icon,
  label,
  onClick,
  tone,
  active,
}: {
  icon: typeof Power;
  label: string;
  onClick: () => void;
  tone: "cut" | "throttled";
  active: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "flex items-center justify-center gap-2 rounded-lg px-3 py-2.5 text-sm font-medium ring-1 transition",
        active
          ? tone === "cut"
            ? "bg-status-cut/15 text-status-cut ring-status-cut/40"
            : "bg-status-throttled/15 text-status-throttled ring-status-throttled/40"
          : "bg-muted/50 text-foreground ring-border hover:bg-muted hover:ring-border-strong",
      )}
    >
      <Icon className="h-4 w-4" />
      {label}
    </button>
  );
}
