import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Access } from "./Access";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// A stand-in for the server: /session says who is in, /login accepts one code.
function server(signedIn: boolean) {
  const fetch = vi.fn(async (path: string, options?: RequestInit) => {
    if (path === "/session") return Response.json({ signed_in: signedIn });
    const ok = JSON.parse(String(options?.body)).token === "s3cret";
    return Response.json({ signed_in: ok }, { status: ok ? 200 : 401 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

// 1
test("someone with a session goes straight to the chat", async () => {
  server(true);
  render(<Access>the chat</Access>);

  await screen.findByText("the chat");
});

// 2
test("a wrong code keeps the door closed and says so", async () => {
  server(false);
  render(<Access>the chat</Access>);

  fireEvent.change(await screen.findByLabelText("Código de acceso"), { target: { value: "wrong" } });
  fireEvent.click(screen.getByText("Entrar"));

  await screen.findByText("El código no es correcto.");
  expect(screen.queryByText("the chat")).toBeNull();
  expect(screen.getByText(/No es un canal oficial/)).toBeTruthy();
});

// 3
test("the right code opens the chat", async () => {
  const fetch = server(false);
  render(<Access>the chat</Access>);

  fireEvent.change(await screen.findByLabelText("Código de acceso"), { target: { value: " s3cret " } });
  fireEvent.click(screen.getByText("Entrar"));

  await waitFor(() => screen.getByText("the chat"));
  expect(JSON.parse(String(fetch.mock.calls[1][1]?.body))).toEqual({ token: "s3cret" });
});
