import path from "node:path"
import fs from "node:fs"
import { defineConfig } from "vite"
import react from "@vitejs/plugin-react"
import tailwindcss from "@tailwindcss/vite"

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    {
      name: "local-brief-preview",
      configureServer(server) {
        server.middlewares.use("/__preview/brief", (_request, response) => {
          const briefPath = path.resolve(import.meta.dirname, "../data/briefs/2026-08-26.json")
          response.setHeader("Content-Type", "application/json")
          response.end(fs.readFileSync(briefPath, "utf-8"))
        })
      },
    },
  ],
  base: "./",
  resolve: {
    alias: { "@": path.resolve(import.meta.dirname, "./src") },
  },
  build: {
    outDir: "../daily_news_dashboard/web",
    emptyOutDir: true,
    chunkSizeWarningLimit: 700,
  },
})
