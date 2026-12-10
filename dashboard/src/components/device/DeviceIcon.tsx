import {
  Laptop,
  Router,
  Smartphone,
  Tv,
  Cpu,
  Speaker,
  type LucideIcon,
} from "lucide-react";
import type { Device } from "@/types";

/** Pick an icon from role + vendor hints. Never guesses beyond coarse class. */
function pickIcon(d: Device): LucideIcon {
  if (d.role === "self") return Laptop;
  if (d.role === "gateway") return Router;
  const v = (d.vendor ?? "").toLowerCase();
  const h = (d.hostname ?? "").toLowerCase();
  if (/tv|roku|chromecast|bravia/.test(v + h)) return Tv;
  if (/raspberry|pi\b|cpu/.test(v + h)) return Cpu;
  if (/sonos|speaker|echo|google home/.test(v + h)) return Speaker;
  if (/apple|samsung|xiaomi|phone|pixel|oneplus|huawei/.test(v + h)) return Smartphone;
  return Cpu;
}

export function DeviceIcon({ device, className }: { device: Device; className?: string }) {
  const Icon = pickIcon(device);
  return <Icon className={className} strokeWidth={1.75} aria-hidden />;
}
