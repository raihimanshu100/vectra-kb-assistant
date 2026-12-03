import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, forward /api to the local FastAPI server.
export default defineConfig({
  plugins: [react()],
  server: { port: 5180, strictPort: true, proxy: { "/api": "http://127.0.0.1:8010" } },
});
