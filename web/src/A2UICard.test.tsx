import { render } from "@testing-library/react";
import { expect, test, vi } from "vitest";

import fixture from "../../backend/tests/fixtures/protocol.json";
import { A2UICard } from "./A2UICard";

const CATALOG = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json";

// A card with one button, shaped like the ones the backend sends.
const withButton = [
  {
    version: "1.0",
    createSurface: {
      surfaceId: "answer",
      catalogId: CATALOG,
      components: [
        { id: "root", component: "Card", child: "more" },
        {
          id: "more",
          component: "Button",
          child: "label",
          action: { event: { name: "ask", userMessage: "Tell me more about Paris" } },
        },
        { id: "label", component: "Text", text: "More" },
      ],
    },
  },
];

// The renderer draws custom elements, so give it a moment to finish.
const settle = () => new Promise((resolve) => setTimeout(resolve, 50));

// 1
test("the fixture card shows its text", async () => {
  const { container } = render(<A2UICard messages={fixture.a2ui.messages} onAction={() => {}} />);
  await settle();

  expect(container.textContent).toContain("Paris.");
});

// 2
test("a button reports its action to the newest handler", async () => {
  const first = vi.fn();
  const second = vi.fn();
  const { container, rerender } = render(<A2UICard messages={withButton} onAction={first} />);
  rerender(<A2UICard messages={withButton} onAction={second} />);
  await settle();

  container.querySelector("button")!.click();
  await settle();

  expect(first).not.toHaveBeenCalled();
  expect(second).toHaveBeenCalledWith("ask", "Tell me more about Paris");
});

// 3
test("a broken card shows a note instead of crashing", () => {
  const { container } = render(<A2UICard messages={[{ nonsense: true }]} onAction={() => {}} />);

  expect(container.textContent).toContain("No se pudo mostrar esta tarjeta.");
});
