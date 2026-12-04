// The only file that uses the A2UI renderer. Mirrors ios/Sources/A2UICardView.swift.
import { renderMarkdown } from "@a2ui/markdown-it";
import { A2uiSurface, MarkdownContext } from "@a2ui/react";
import { MessageProcessor } from "@a2ui/web_core";
import { basicCatalog } from "@a2ui/web_core/catalogs/basic/v1";
import { useRef, useState } from "react";

import type { A2uiMessage } from "./protocol";

type Props = {
  messages: A2uiMessage[];
  onAction: (name: string, message: string) => void;
};

export function A2UICard({ messages, onAction }: Props) {
  // 1
  const latest = useRef(onAction);
  latest.current = onAction;

  // 2
  const [surface] = useState(() => {
    try {
      const processor = new MessageProcessor([basicCatalog], (action) =>
        // 3
        latest.current(action.name, action.userMessage ?? action.name),
      );
      processor.processMessages(messages as never);
      return Array.from(processor.model.surfacesMap.values())[0];
    } catch (error) {
      console.error("A2UI renderer error", error);
      return undefined;
    }
  });

  if (!surface) return <p className="note">No se pudo mostrar esta tarjeta.</p>;
  // 4
  return (
    <MarkdownContext.Provider value={renderMarkdown}>
      <A2uiSurface surface={surface} />
    </MarkdownContext.Provider>
  );
}
