import { expect, test } from "vitest";

// The same fixture the backend and the iOS tests read.
import fixture from "../../backend/tests/fixtures/protocol.json";
import { canSend, initialState, reduce, uiAction, userMessage, type State } from "./chat";
import type { ServerEvent } from "./protocol";

const server = (event: unknown) => ({ type: "server", event: event as ServerEvent }) as const;

function connected(): State {
  return reduce(initialState("thread-1"), { type: "connected" });
}

// 1
test("client events match the shared fixture", () => {
  const state = connected();
  expect(userMessage(state, "What is the capital of France?")).toEqual(fixture.user_message);
  expect(uiAction(state, "ask", "Tell me more about Paris")).toEqual(fixture.ui_action);
});

// 2
test("a run shows the question, the steps, the text and the card", () => {
  let state = reduce(connected(), { type: "sent", text: "What is the capital of France?" });
  expect(canSend(state)).toBe(false);

  for (const name of ["run_started", "step", "text", "a2ui", "run_finished"] as const) {
    state = reduce(state, server(fixture[name]));
  }

  expect(state.messages.map((message) => message.role)).toEqual(["user", "assistant"]);
  expect(state.messages[1]).toMatchObject({
    text: "Paris.",
    steps: ["Searching: capital of France"],
    ui: fixture.a2ui.messages,
  });
  expect(state.steps).toEqual([]);
  expect(canSend(state)).toBe(true);
});

// 3
test("an error ends the run and is shown", () => {
  let state = reduce(connected(), { type: "sent", text: "Hello" });
  state = reduce(state, server(fixture.error));

  expect(state.messages.at(-1)).toMatchObject({ role: "error", text: "The model call failed." });
  expect(canSend(state)).toBe(true);
});

test("losing the connection stops the run", () => {
  let state = reduce(connected(), { type: "sent", text: "Hello" });
  state = reduce(state, { type: "disconnected" });

  expect(state.isRunning).toBe(false);
  expect(canSend(state)).toBe(false);
});

test("an unknown event changes nothing", () => {
  const state = connected();
  expect(reduce(state, server({ type: "something_new" }))).toBe(state);
});
