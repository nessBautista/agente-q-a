import { useEffect, useReducer, useRef } from "react";

import { canSend, initialState, reduce, uiAction, userMessage } from "./chat";
import type { ClientEvent, ServerEvent } from "./protocol";

// 1
function socketAddress(): string {
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return `${scheme}://${window.location.host}/ws`;
}

export function useChat() {
  const [state, dispatch] = useReducer(reduce, crypto.randomUUID(), initialState);
  const socket = useRef<WebSocket | null>(null);

  // 2
  useEffect(() => {
    const opened = new WebSocket(socketAddress());
    socket.current = opened;
    opened.onopen = () => dispatch({ type: "connected" });
    opened.onclose = () => dispatch({ type: "disconnected" });
    opened.onmessage = (raw) =>
      dispatch({ type: "server", event: JSON.parse(raw.data) as ServerEvent });
    return () => opened.close();
  }, []);

  // 3
  function start(event: ClientEvent, shownAs: string) {
    if (!canSend(state)) return;
    socket.current?.send(JSON.stringify(event));
    dispatch({ type: "sent", text: shownAs });
  }

  return {
    state,
    send: (text: string) => start(userMessage(state, text), text),
    tapCard: (name: string, message: string) => start(uiAction(state, name, message), message),
  };
}
