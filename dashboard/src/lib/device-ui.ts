import type { ControlState, Device, DeviceRole } from "@/types";

export const STATE_LABEL: Record<ControlState, string> = {
  normal: "Online",
  throttled: "Throttled",
  cut: "Cut off",
};

export const STATE_TONE: Record<ControlState, "normal" | "throttled" | "cut"> = {
  normal: "normal",
  throttled: "throttled",
  cut: "cut",
};

export const ROLE_LABEL: Record<DeviceRole, string> = {
  self: "This device",
  gateway: "Router",
  device: "Device",
};

/** Sort: self first, then gateway, then devices by IP. */
export function sortDevices(devices: Device[]): Device[] {
  const rank: Record<DeviceRole, number> = { self: 0, gateway: 1, device: 2 };
  return [...devices].sort(
    (a, b) =>
      rank[a.role] - rank[b.role] ||
      a.ip.localeCompare(b.ip, undefined, { numeric: true }),
  );
}
