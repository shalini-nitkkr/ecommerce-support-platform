import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development, /api is proxied to the FastAPI backend (http://localhost:8000), so no CORS setup is needed.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
  proxy: { "/api": { target: "http://127.0.0.1:8000", changeOrigin: true } },
  },
});
