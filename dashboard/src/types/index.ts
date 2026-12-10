/**
 * Wire types — these mirror the engine's Pydantic schemas (engine/app/schemas).
 * Keep them in sync; they are the single source of truth for the UI.
 */

export type DeviceRole = "self" | "gateway" | "device";
export type ControlState = "normal" | "throttled" | "cut";
export type ActivitySource = "dns" | "sni";

export interface Device {
  id: string;
  ip: string;
  mac: string;
  hostname: string | null;
  vendor: string | null;
  role: DeviceRole;
  state: ControlState;
  throttle_pct: number;
  is_online: boolean;
  first_seen: string;
  last_seen: string;
}

export interface ActivityRecord {
  device_id: string;
  hostname: string;
  source: ActivitySource;
  timestamp: string;
}

export interface BlockedDomain {
  domain: string;
  created_at: string;
}

export interface SystemHealth {
  status: string;
  version: string;
  capture_available: boolean;
  control_enabled: boolean;
  interface: {
    name: string;
    ip: string;
    subnet: string;
    gateway: string;
  } | null;
  scan_interval: number;
}

/** Events pushed over the /ws WebSocket. */
export type LiveEvent =
  | { type: "device.discovered"; data: { id: string; ip: string } }
  | { type: "device.updated"; data: { id: string; ip: string } }
  | { type: "device.lost"; data: { id: string } }
  | { type: "device.status_changed"; data: { id: string; state: ControlState } }
  | { type: "activity"; data: { device_id: string; hostname: string; source: ActivitySource } }
  | { type: "scan.complete"; data: { count: number } };
