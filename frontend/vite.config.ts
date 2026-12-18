import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { host: "0.0.0.0", port: 5173 },
  build: {
    // MapLibre GL ships as a single ~1 MB module (about 290 kB gzipped) and is already split
    // into its own cached chunk, so the default 500 kB warning is expected noise here.
    chunkSizeWarningLimit: 1200,
  },
});
