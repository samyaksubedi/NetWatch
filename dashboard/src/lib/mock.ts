/**
 * Demo data used when the engine is unreachable, so the dashboard is fully
 * explorable during UI development (and in screenshots) without Npcap/admin.
 * The UI clearly labels this as "Demo data" when it is in use.
 */
import type { ActivityRecord, Device } from "@/types";

const now = Date.now();
const iso = (minsAgo: number) => new Date(now - minsAgo * 60_000).toISOString();

export const MOCK_DEVICES: Device[] = [
  {
    id: "self00000001", ip: "192.168.1.42", mac: "a4:83:e7:2c:11:08",
    hostname: "This Laptop", vendor: "Apple", role: "self", state: "normal",
    throttle_pct: 100, is_online: true, first_seen: iso(600), last_seen: iso(0),
  },
  {
    id: "gw0000000002", ip: "192.168.1.1", mac: "f0:9f:c2:aa:bb:cc",
    hostname: "Home Router", vendor: "Ubiquiti", role: "gateway", state: "normal",
    throttle_pct: 100, is_online: true, first_seen: iso(600), last_seen: iso(0),
  },
  {
    id: "dev000000003", ip: "192.168.1.57", mac: "3c:5a:b4:12:98:77",
    hostname: null, vendor: "Samsung", role: "device", state: "throttled",
    throttle_pct: 35, is_online: true, first_seen: iso(240), last_seen: iso(1),
  },
  {
    id: "dev000000004", ip: "192.168.1.63", mac: "dc:a6:32:af:00:21",
    hostname: "Living Room TV", vendor: "Raspberry Pi", role: "device", state: "cut",
    throttle_pct: 0, is_online: true, first_seen: iso(180), last_seen: iso(2),
  },
  {
    id: "dev000000005", ip: "192.168.1.71", mac: "b8:27:eb:55:43:19",
    hostname: null, vendor: "Google", role: "device", state: "normal",
    throttle_pct: 100, is_online: true, first_seen: iso(90), last_seen: iso(0),
  },
  {
    id: "dev000000006", ip: "192.168.1.88", mac: "7c:2f:80:de:ad:be",
    hostname: "Work Phone", vendor: "Xiaomi", role: "device", state: "normal",
    throttle_pct: 100, is_online: false, first_seen: iso(400), last_seen: iso(45),
  },
];

const HOSTS = [
  ["www.youtube.com", "sni"], ["googlevideo.com", "sni"], ["i.ytimg.com", "dns"],
  ["www.instagram.com", "sni"], ["graph.facebook.com", "dns"], ["cdn.jsdelivr.net", "dns"],
  ["api.spotify.com", "sni"], ["gateway.icloud.com", "sni"], ["dns.google", "dns"],
] as const;

export function mockActivity(deviceId: string, n = 24): ActivityRecord[] {
  return Array.from({ length: n }, (_, i) => {
    const [hostname, source] = HOSTS[i % HOSTS.length];
    return {
      device_id: deviceId,
      hostname,
      source: source as "dns" | "sni",
      timestamp: new Date(now - i * 23_000).toISOString(),
    };
  });
}

/** Synthetic throughput series for the sparkline (kbps). */
export function mockThroughput(seed = 1, points = 40): number[] {
  const out: number[] = [];
  let v = 40 + seed * 7;
  for (let i = 0; i < points; i++) {
    v = Math.max(2, v + (Math.sin(i / 3 + seed) * 12) + (Math.random() * 16 - 8));
    out.push(Math.round(v));
  }
  return out;
}
