"use client";

import { Globe, Lock } from "lucide-react";
import { relativeTime } from "@/lib/utils";
import type { ActivityRecord } from "@/types";

export function ActivityFeed({ records }: { records: ActivityRecord[] }) {
  if (records.length === 0) {
    return (
      <p className="py-8 text-center text-sm text-muted-fg">
        No hostnames captured yet. Activity appears here as the device browses.
      </p>
    );
  }
  return (
    <ul className="divide-y divide-border/50">
      {records.map((r, i) => (
        <li key={`${r.timestamp}-${i}`} className="flex items-center gap-3 py-2">
          <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-muted/50 text-muted-fg">
            {r.source === "sni" ? <Lock className="h-3.5 w-3.5" /> : <Globe className="h-3.5 w-3.5" />}
          </span>
          <span className="truncate font-mono text-sm">{r.hostname}</span>
          <span className="ml-auto shrink-0 text-xs uppercase tracking-wide text-muted-fg/70">
            {r.source}
          </span>
          <span className="w-16 shrink-0 text-right text-xs text-muted-fg">
            {relativeTime(r.timestamp)}
          </span>
        </li>
      ))}
    </ul>
  );
}
