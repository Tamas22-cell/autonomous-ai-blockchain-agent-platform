import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      "/health": "https://autonomous-ai-blockchain-agent-api-emau.onrender.com",
      "/api": "https://autonomous-ai-blockchain-agent-api-emau.onrender.com",
    },
  },
});
