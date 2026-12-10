/**
 * Typed client for the NetWatch engine REST API.
 * Base URL comes from NEXT_PUBLIC_ENGINE_URL; every call is thin and typed.
 */
import type {
  ActivityRecord,
  BlockedDomain,
  Device,
  SystemHealth,
} from "@/types";

const BASE = process.env.NEXT_PUBLIC_ENGINE_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new ApiError(res.status, detail?.detail ?? res.statusText);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export const api = {
  health: () => request<SystemHealth>("/system/health"),
  devices: () => request<Device[]>("/devices"),
  device: (id: string) => request<Device>(`/devices/${id}`),
  rescan: () => request<{ devices: number }>("/devices/rescan", { method: "POST" }),
  setLabel: (id: string, hostname: string) =>
    request<Device>(`/devices/${id}/label`, {
      method: "PATCH",
      body: JSON.stringify({ hostname }),
    }),

  // control
  cutoff: (id: string) => request(`/devices/${id}/cutoff`, { method: "POST" }),
  restore: (id: string) => request(`/devices/${id}/restore`, { method: "POST" }),
  throttle: (id: string, percent: number) =>
    request(`/devices/${id}/throttle`, {
      method: "POST",
      body: JSON.stringify({ percent }),
    }),

  // blocking
  blocks: (id: string) => request<BlockedDomain[]>(`/devices/${id}/blocks`),
  block: (id: string, domain: string) =>
    request(`/devices/${id}/block`, { method: "POST", body: JSON.stringify({ domain }) }),
  unblock: (id: string, domain: string) =>
    request(`/devices/${id}/block`, { method: "DELETE", body: JSON.stringify({ domain }) }),

  // activity
  activity: (id: string, limit = 100) =>
    request<ActivityRecord[]>(`/devices/${id}/activity?limit=${limit}`),
};

export const WS_URL =
  process.env.NEXT_PUBLIC_ENGINE_WS ?? "ws://127.0.0.1:8000/ws";
