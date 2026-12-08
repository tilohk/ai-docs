import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const backend = "http://localhost:8000";
const apiPaths = ["/documents", "/search", "/chat", "/audit", "/health"];

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: Object.fromEntries(apiPaths.map((path) => [path, backend])),
  },
  build: {
    outDir: "dist",
  },
});
