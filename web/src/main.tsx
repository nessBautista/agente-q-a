import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { Access } from "./Access";
import { App } from "./App";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Access>
      <App />
    </Access>
  </StrictMode>,
);
