// The door in front of the chat. iOS has no such screen: its token is in LocalConfig.
import { type FormEvent, type ReactNode, useEffect, useState } from "react";

type Status = "checking" | "out" | "in";

export function Access({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<Status>("checking");
  const [code, setCode] = useState("");
  const [failed, setFailed] = useState(false);

  // 1
  useEffect(() => {
    fetch("/session")
      .then((response) => response.json())
      .then((body) => setStatus(body.signed_in ? "in" : "out"))
      .catch(() => setStatus("out"));
  }, []);

  // 2
  async function submit(event: FormEvent) {
    event.preventDefault();
    const response = await fetch("/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: code.trim() }),
    });
    setFailed(!response.ok);
    if (response.ok) setStatus("in");
  }

  // 3
  if (status === "in") return <>{children}</>;
  if (status === "checking") return null;
  return (
    <main>
      <p className="disclaimer">Ejercicio de evaluación. No es un canal oficial de Banamex.</p>
      <form className="access" onSubmit={submit}>
        <h1>Asistente virtual</h1>
        <label htmlFor="code">Código de acceso</label>
        <input
          id="code"
          type="password"
          value={code}
          onChange={(event) => setCode(event.target.value)}
          autoFocus
        />
        <button disabled={!code.trim()}>Entrar</button>
        {failed && <p className="note failed">El código no es correcto.</p>}
      </form>
    </main>
  );
}
