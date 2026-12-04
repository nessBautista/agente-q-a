import { type FormEvent, useEffect, useRef, useState } from "react";

import { A2UICard } from "./A2UICard";
import { canSend, type Message } from "./chat";
import { useChat } from "./useChat";

const STATUS = { connecting: "Conectando…", connected: "Conectado", disconnected: "Desconectado" };

export function App() {
  const { state, send, tapCard } = useChat();
  const [draft, setDraft] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  // 1
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [state.messages, state.steps, state.isRunning]);

  function submit(event: FormEvent) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || !canSend(state)) return;
    setDraft("");
    send(text);
  }

  return (
    <main>
      <header>
        <p className="disclaimer">Ejercicio de evaluación. No es un canal oficial de Banamex.</p>
        <div className="bar">
          <h1>Asistente virtual</h1>
          <p className={`note status ${state.status}`}>{STATUS[state.status]}</p>
        </div>
      </header>

      <section className="messages">
        {state.messages.length === 0 && !state.isRunning && (
          <p className="empty">Pregunta sobre productos, comisiones, requisitos o trámites.</p>
        )}
        {state.messages.map((message) => (
          <Row key={message.id} message={message} onAction={tapCard} />
        ))}
        {state.isRunning && (
          <div className="row assistant">
            <Steps steps={state.steps} />
            <p className="note thinking">Pensando…</p>
          </div>
        )}
        <div ref={bottom} />
      </section>

      <form className="composer" onSubmit={submit}>
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Escribe tu pregunta"
          aria-label="Mensaje"
        />
        <button disabled={!canSend(state)}>Enviar</button>
      </form>
    </main>
  );
}

// 2
function Row({ message, onAction }: { message: Message; onAction: (name: string, text: string) => void }) {
  return (
    <div className={`row ${message.role}`}>
      <Steps steps={message.steps} />
      {message.text && <p className="text">{message.text}</p>}
      {/* 3 */}
      {message.ui.length > 0 && <A2UICard messages={message.ui} onAction={onAction} />}
    </div>
  );
}

function Steps({ steps }: { steps: string[] }) {
  return (
    <>
      {steps.map((step, index) => (
        <p key={index} className="note step">
          {step}
        </p>
      ))}
    </>
  );
}
