import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  // The backend serves this folder. See serve_web in backend/app/main.py.
  build: { outDir: "../backend/web_dist", emptyOutDir: true },
  test: { environment: "jsdom" },
});
