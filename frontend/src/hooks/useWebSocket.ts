import { useEffect, useRef, useState } from "react";
import { wsLogsUrl } from "../api/client";

export type LogEvent = {
  type: string;
  run_id?: string;
  agent?: string;
  content?: string;
  timestamp?: string;
  tokens?: number;
  status?: string;
  tool?: string;
  input?: string;
};

export function useWebSocket(onEvent?: (event: LogEvent) => void) {
  const [connected, setConnected] = useState(false);
  const callbackRef = useRef(onEvent);
  callbackRef.current = onEvent;

  useEffect(() => {
    const ws = new WebSocket(wsLogsUrl());
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (msg) => {
      try {
        const event = JSON.parse(msg.data) as LogEvent;
        if (event.type === "ping") return;
        callbackRef.current?.(event);
      } catch {
        /* ignore */
      }
    };
    return () => ws.close();
  }, []);

  return { connected };
}
