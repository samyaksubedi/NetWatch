"use client";

import { useEffect, useRef, useState } from "react";
import { WS_URL } from "@/lib/api";
import type { LiveEvent } from "@/types";

type Status = "connecting" | "open" | "closed";

/**
 * Subscribes to the engine's /ws stream and invokes `onEvent` for each message.
 * Auto-reconnects with backoff; reports connection status for the header badge.
 */
export function useLiveEvents(onEvent: (e: LiveEvent) => void) {
  const [status, setStatus] = useState<Status>("connecting");
  const handler = useRef(onEvent);

  // Keep the latest callback in the ref without re-opening the socket.
  useEffect(() => {
    handler.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let retry = 0;
    let timer: ReturnType<typeof setTimeout>;
    let closed = false;

    const connect = () => {
      setStatus("connecting");
      try {
        ws = new WebSocket(WS_URL);
      } catch {
        schedule();
        return;
      }
      ws.onopen = () => {
        retry = 0;
        setStatus("open");
      };
      ws.onmessage = (ev) => {
        try {
          handler.current(JSON.parse(ev.data) as LiveEvent);
        } catch {
          /* ignore malformed frame */
        }
      };
      ws.onclose = () => {
        setStatus("closed");
        if (!closed) schedule();
      };
      ws.onerror = () => ws?.close();
    };

    const schedule = () => {
      retry = Math.min(retry + 1, 6);
      timer = setTimeout(connect, 500 * 2 ** (retry - 1));
    };

    connect();
    return () => {
      closed = true;
      clearTimeout(timer);
      ws?.close();
    };
  }, []);

  return status;
}
