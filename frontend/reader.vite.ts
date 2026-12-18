import path from "node:path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
export default defineConfig(({ mode }) => ({
  root: "reader",
  base: "./",
  plugins: [react(), tailwind()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  build: {
    outDir:
      mode === "fixture" ? "../../build/fixture" : "../../build/edition-web",
    emptyOutDir: true,
  },
}));
