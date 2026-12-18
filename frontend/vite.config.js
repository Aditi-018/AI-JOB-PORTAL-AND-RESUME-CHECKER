import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // The browser calls /api/... on the Vite dev server, which forwards to FastAPI.
    // Same origin in the browser means no CORS setup is needed during development.
    proxy: { "/api": { target: "http://localhost:8000", changeOrigin: true } },
  },
  test: { environment: "node" },
});
