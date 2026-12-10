import { useCallback, useEffect, useRef, useState } from "react";
import type { Job } from "../types/api";

export type ConnectionState =
  | "connecting"
  | "connected"
  | "disconnected"
  | "reconnecting";

interface UseWebSocketOptions {
  onJobsUpdate: (jobs: Job[]) => void;
  enabled?: boolean;
}

const MAX_ATTEMPTS = 10;
const BASE_DELAY = 1000;
const MAX_DELAY = 30_000;

/**
 * Keep a WebSocket open against `/ws` and feed queue snapshots to the caller.
 *
 * Reconnects with exponential backoff while the page is alive, and tears the
 * socket down cleanly on unmount.
 */
export function useWebSocket({
  onJobsUpdate,
  enabled = true,
}: UseWebSocketOptions) {
  const [connectionState, setConnectionState] =
    useState<ConnectionState>("connecting");

  const socketRef = useRef<WebSocket | null>(null);
  const timerRef = useRef<number | null>(null);
  const attemptsRef = useRef(0);
  const shouldReconnectRef = useRef(enabled);
  const onJobsUpdateRef = useRef(onJobsUpdate);
  const connectRef = useRef<() => void>(() => {});

  useEffect(() => {
    onJobsUpdateRef.current = onJobsUpdate;
  }, [onJobsUpdate]);

  const clearTimer = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const scheduleRetry = useCallback(() => {
    if (!shouldReconnectRef.current || attemptsRef.current >= MAX_ATTEMPTS) {
      setConnectionState("disconnected");
      return;
    }

    const delay = Math.min(BASE_DELAY * 2 ** attemptsRef.current, MAX_DELAY);
    attemptsRef.current += 1;
    setConnectionState("reconnecting");
    timerRef.current = window.setTimeout(() => connectRef.current(), delay);
  }, []);

  const connect = useCallback(() => {
    if (!shouldReconnectRef.current) return;

    const current = socketRef.current;
    if (
      current &&
      (current.readyState === WebSocket.OPEN ||
        current.readyState === WebSocket.CONNECTING)
    ) {
      return;
    }

    clearTimer();
    setConnectionState(attemptsRef.current === 0 ? "connecting" : "reconnecting");

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    let socket: WebSocket;
    try {
      socket = new WebSocket(`${protocol}//${window.location.host}/ws`);
    } catch {
      scheduleRetry();
      return;
    }

    socketRef.current = socket;

    socket.onopen = () => {
      attemptsRef.current = 0;
      setConnectionState("connected");
    };

    socket.onmessage = (event: MessageEvent<string>) => {
      try {
        const payload: unknown = JSON.parse(event.data);
        if (Array.isArray(payload)) {
          onJobsUpdateRef.current(payload as Job[]);
        }
      } catch {
        // Ignore malformed frames; the next snapshot will resync the UI.
      }
    };

    socket.onclose = () => {
      if (socketRef.current === socket) {
        socketRef.current = null;
      }
      scheduleRetry();
    };

    socket.onerror = () => {
      socket.close();
    };
  }, [clearTimer, scheduleRetry]);

  connectRef.current = connect;

  const disconnect = useCallback(() => {
    shouldReconnectRef.current = false;
    clearTimer();

    const socket = socketRef.current;
    socketRef.current = null;
    if (socket) {
      socket.onopen = null;
      socket.onmessage = null;
      socket.onclose = null;
      socket.onerror = null;
      socket.close(1000, "client disconnect");
    }

    setConnectionState("disconnected");
  }, [clearTimer]);

  const reconnect = useCallback(() => {
    shouldReconnectRef.current = true;
    attemptsRef.current = 0;

    const socket = socketRef.current;
    socketRef.current = null;
    if (socket) {
      socket.onclose = null;
      socket.close(1000, "manual reconnect");
    }

    connect();
  }, [connect]);

  useEffect(() => {
    shouldReconnectRef.current = enabled;
    if (enabled) {
      attemptsRef.current = 0;
      connect();
    } else {
      disconnect();
    }

    return () => {
      shouldReconnectRef.current = false;
      disconnect();
    };
  }, [enabled, connect, disconnect]);

  return { connectionState, reconnect };
}
