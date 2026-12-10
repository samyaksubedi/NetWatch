import {
  Laptop,
  Router,
  Smartphone,
  Tv,
  Cpu,
  Speaker,
} from "lucide-react";
import type { Device } from "@/types";

type IconKey = "laptop" | "router" | "tv" | "cpu" | "speaker" | "phone";

/** Pick an icon key from role + vendor hints. Never guesses beyond coarse class. */
function pickKey(d: Device): IconKey {
  if (d.role === "self") return "laptop";
  if (d.role === "gateway") return "router";
  const v = (d.vendor ?? "").toLowerCase();
  const h = (d.hostname ?? "").toLowerCase();
  const hay = v + h;
  if (/tv|roku|chromecast|bravia/.test(hay)) return "tv";
  if (/raspberry|pi\b|cpu/.test(hay)) return "cpu";
  if (/sonos|speaker|echo|google home/.test(hay)) return "speaker";
  if (/apple|samsung|xiaomi|phone|pixel|oneplus|huawei/.test(hay)) return "phone";
  return "cpu";
}

export function DeviceIcon({ device, className }: { device: Device; className?: string }) {
  const props = { className, strokeWidth: 1.75, "aria-hidden": true } as const;
  switch (pickKey(device)) {
    case "laptop":
      return <Laptop {...props} />;
    case "router":
      return <Router {...props} />;
    case "tv":
      return <Tv {...props} />;
    case "speaker":
      return <Speaker {...props} />;
    case "phone":
      return <Smartphone {...props} />;
    default:
      return <Cpu {...props} />;
  }
}
