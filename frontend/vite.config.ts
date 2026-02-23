import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  base: "/accounting/",
  resolve: {
    alias: { "@": path.resolve(__dirname, "src") },
  },
  server: {
    proxy: {
      "/accounting/api": { target: "http://localhost:8000", changeOrigin: true },
      "/accounting/health": { target: "http://localhost:8000", changeOrigin: true },
    },
  },
  preview: {
    port: 4173,
    host: true,
    proxy: {
      "/accounting/api": { target: "http://localhost:8000", changeOrigin: true },
      "/accounting/health": { target: "http://localhost:8000", changeOrigin: true },
    },
  },
});
