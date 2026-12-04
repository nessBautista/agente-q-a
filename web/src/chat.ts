import type { A2uiMessage, ClientEvent, ServerEvent } from "./protocol";

export type Message = {
  id: number;
  role: "user" | "assistant" | "error";
  text: string;
  steps: string[];
  ui: A2uiMessage[];
};

export type Status = "connecting" | "connected" | "disconnected";

// 1
export type State = {
  steps: string[];
  messages: Message[];
  status: Status;
  isRunning: boolean;
  threadId: string;
};

// 2
export type Action =
  | { type: "connected" }
  | { type: "disconnected" }
  | { type: "sent"; text: string }
  | { type: "server"; event: ServerEvent };

export function initialState(threadId: string): State {
  return { steps: [], messages: [], status: "connecting", isRunning: false, threadId };
}

export function canSend(state: State): boolean {
  return state.status === "connected" && !state.isRunning;
}

// 3
export function userMessage(state: State, text: string): ClientEvent {
  return { type: "user_message", thread_id: state.threadId, text };
}

export function uiAction(state: State, name: string, message: string): ClientEvent {
  return { type: "ui_action", thread_id: state.threadId, name, message };
}

function message(state: State, fields: Partial<Message>): Message {
  return { id: state.messages.length, role: "assistant", text: "", steps: [], ui: [], ...fields };
}

// 4
export function reduce(state: State, action: Action): State {
  switch (action.type) {
    case "connected":
      return { ...state, status: "connected" };
    case "disconnected":
      return { ...state, status: "disconnected", isRunning: false };
    case "sent":
      return {
        ...state,
        messages: [...state.messages, message(state, { role: "user", text: action.text })],
        isRunning: true,
        steps: [],
      };
    case "server":
      return reduceServer(state, action.event);
  }
}

function reduceServer(state: State, event: ServerEvent): State {
  switch (event.type) {
    case "step":
      return { ...state, steps: [...state.steps, event.summary] };
    case "text":
      return {
        ...state,
        messages: [...state.messages, message(state, { text: event.text, steps: state.steps })],
        steps: [],
      };
    // 5
    case "a2ui": {
      const last = state.messages.at(-1);
      if (last?.role === "assistant") {
        return { ...state, messages: [...state.messages.slice(0, -1), { ...last, ui: event.messages }] };
      }
      return {
        ...state,
        messages: [...state.messages, message(state, { steps: state.steps, ui: event.messages })],
        steps: [],
      };
    }
    case "run_finished":
      return { ...state, isRunning: false };
    case "error":
      return {
        ...state,
        messages: [...state.messages, message(state, { role: "error", text: event.message })],
        isRunning: false,
      };
    default:
      return state;
  }
}
