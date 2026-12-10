"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { MonitorSmartphone, Ban, Gauge, WifiOff } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { DeviceCard } from "@/components/device/DeviceCard";
import { DeviceDetail } from "@/components/device/DeviceDetail";
import { GlassCard } from "@/components/ui/primitives";
import { useLiveEvents } from "@/hooks/useLiveEvents";
import { api } from "@/lib/api";
import { MOCK_DEVICES, mockActivity, mockThroughput } from "@/lib/mock";
import { sortDevices } from "@/lib/device-ui";
import type { ActivityRecord, Device, LiveEvent, SystemHealth } from "@/types";

export function DashboardView() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [demo, setDemo] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [rescanning, setRescanning] = useState(false);
  const [liveActivity, setLiveActivity] = useState<ActivityRecord[]>([]);
  const trends = useRef<Map<string, number[]>>(new Map());

  // --- initial load (falls back to demo data if engine is unreachable) ---
  const load = useCallback(async () => {
    try {
      const [h, d] = await Promise.all([api.health(), api.devices()]);
      setHealth(h);
      setDevices(d);
      setDemo(false);
    } catch {
      setHealth(null);
      setDevices(MOCK_DEVICES);
      setDemo(true);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  // stable per-device sparkline series
  const trendFor = useCallback((id: string, seed: number) => {
    if (!trends.current.has(id)) trends.current.set(id, mockThroughput(seed));
    return trends.current.get(id)!;
  }, []);

  // --- live updates ---
  const onEvent = useCallback((e: LiveEvent) => {
    if (e.type === "activity") {
      setLiveActivity((prev) => [{ ...e.data, timestamp: new Date().toISOString() }, ...prev].slice(0, 200));
    } else if (e.type === "device.status_changed") {
      setDevices((prev) =>
        prev.map((d) => (d.id === e.data.id ? { ...d, state: e.data.state } : d)),
      );
    } else if (e.type === "scan.complete") {
      void load();
    }
  }, [load]);
  const wsStatus = useLiveEvents(onEvent);

  const rescan = useCallback(async () => {
    setRescanning(true);
    try {
      if (!demo) await api.rescan();
      await load();
    } finally {
      setTimeout(() => setRescanning(false), 400);
    }
  }, [demo, load]);

  // optimistic action runner
  const runAction = useCallback(
    (fn: () => Promise<unknown>) => {
      fn()
        .then(() => load())
        .catch(() => {});
    },
    [load],
  );

  const sorted = useMemo(() => sortDevices(devices), [devices]);
  const selectedDevice = sorted.find((d) => d.id === selected) ?? null;

  const stats = useMemo(() => {
    const controllable = devices.filter((d) => d.role === "device");
    return {
      online: devices.filter((d) => d.is_online).length,
      total: devices.length,
      throttled: controllable.filter((d) => d.state === "throttled").length,
      cut: controllable.filter((d) => d.state === "cut").length,
    };
  }, [devices]);

  return (
    <div className="min-h-dvh">
      <Header
        health={health}
        wsStatus={wsStatus}
        demo={demo}
        onRescan={rescan}
        rescanning={rescanning}
      />

      <main className="mx-auto max-w-7xl px-5 py-6">
        {demo && (
          <div className="mb-5 flex items-center gap-2 rounded-xl bg-status-self/10 px-4 py-2.5 text-sm text-status-self ring-1 ring-status-self/20">
            <WifiOff className="h-4 w-4" />
            Engine not reachable — showing demo data. Start the engine on{" "}
            <code className="font-mono">127.0.0.1:8000</code> to go live.
          </div>
        )}

        {/* summary stats */}
        <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat icon={MonitorSmartphone} label="Devices online" value={`${stats.online}/${stats.total}`} tone="normal" />
          <Stat icon={Gauge} label="Throttled" value={String(stats.throttled)} tone="throttled" />
          <Stat icon={Ban} label="Cut off" value={String(stats.cut)} tone="cut" />
          <Stat icon={MonitorSmartphone} label="Scan interval" value={`${health?.scan_interval ?? 15}s`} tone="self" />
        </div>

        {/* grid + detail split */}
        <div className="grid gap-5 lg:grid-cols-[1fr_380px]">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3 content-start">
            {sorted.map((d, i) => (
              <DeviceCard
                key={d.id}
                device={d}
                trend={trendFor(d.id, i + 1)}
                active={d.id === selected}
                onSelect={setSelected}
              />
            ))}
          </div>

          <aside className="lg:sticky lg:top-20 lg:h-[calc(100dvh-7rem)]">
            {selectedDevice ? (
              <DeviceDetail
                device={selectedDevice}
                demo={demo}
                controlEnabled={health?.control_enabled ?? false}
                liveActivity={liveActivity}
                onClose={() => setSelected(null)}
                onAction={runAction}
              />
            ) : (
              <GlassCard className="grid h-full min-h-56 place-items-center p-8 text-center">
                <div className="space-y-2 text-muted-fg">
                  <MonitorSmartphone className="mx-auto h-8 w-8 opacity-50" />
                  <p className="text-sm">Select a device to see live activity and controls.</p>
                </div>
              </GlassCard>
            )}
          </aside>
        </div>
      </main>
    </div>
  );
}

function Stat({
  icon: Icon,
  label,
  value,
  tone,
}: {
  icon: typeof Gauge;
  label: string;
  value: string;
  tone: "normal" | "throttled" | "cut" | "self";
}) {
  const color = {
    normal: "text-status-normal",
    throttled: "text-status-throttled",
    cut: "text-status-cut",
    self: "text-status-self",
  }[tone];
  return (
    <GlassCard className="flex items-center gap-3 p-4">
      <span className={`grid h-9 w-9 place-items-center rounded-lg bg-muted/50 ${color}`}>
        <Icon className="h-4.5 w-4.5" />
      </span>
      <div>
        <p className="text-xs text-muted-fg">{label}</p>
        <p className="font-mono text-lg font-semibold leading-tight">{value}</p>
      </div>
    </GlassCard>
  );
}
