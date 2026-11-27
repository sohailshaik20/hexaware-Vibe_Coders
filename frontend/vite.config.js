import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const backend = env.VITE_BACKEND_URL || "http://localhost:8000";
  return {
    plugins: [react()],
    server: {
      port: 5173,
      // The browser calls /api/... on the Vite server, which forwards to FastAPI (no CORS issues).
      proxy: { "/api": { target: backend, changeOrigin: true } },
    },
    build: { chunkSizeWarningLimit: 6000 },
    test: {
      environment: "jsdom",
      globals: true,
      setupFiles: "./src/__tests__/setup.js",
    },
  };
});
