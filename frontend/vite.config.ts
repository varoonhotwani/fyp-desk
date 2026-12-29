import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development, /api goes to the local back end. In production, Nginx does this job.
export default defineConfig({
  plugins: [react()],
  // Keep every asset as a file, because the Content-Security-Policy does not allow data: addresses.
  build: { assetsInlineLimit: 0 },
  server: { proxy: { "/api": "http://localhost:8000" } },
});
