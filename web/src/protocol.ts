// The wire protocol. Mirrors backend/app/protocol.py and ios/Sources/Protocol.swift.

// 1
export type ClientEvent =
  | { type: "user_message"; thread_id: string; text: string }
  | { type: "ui_action"; thread_id: string; name: string; message: string };

// An A2UI message. Only the renderer in A2UICard.tsx looks inside.
export type A2uiMessage = Record<string, unknown>;

// 2
export type ServerEvent =
  | { type: "run_started"; run_id: string }
  | { type: "step"; run_id: string; node: string; summary: string }
  | { type: "text"; run_id: string; text: string }
  | { type: "a2ui"; run_id: string; messages: A2uiMessage[] }
  | { type: "run_finished"; run_id: string }
  | { type: "error"; run_id?: string | null; message: string };
