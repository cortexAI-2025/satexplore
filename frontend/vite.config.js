import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => ({
  plugins: [react()],

  // Capacitor WebView needs relative asset paths
  base: "./",

  build: {
    outDir: "dist",
    sourcemap: mode !== "production",
    // Chunk splitting for faster WebView load
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ["react", "react-dom"],
          leaflet: ["leaflet", "react-leaflet"],
          charts:  ["recharts"],
        },
      },
    },
  },

  server: {
    port: 3000,
    proxy: {
      "/api":     { target: "http://localhost:8000", changeOrigin: true },
      "/outputs": { target: "http://localhost:8000", changeOrigin: true },
    },
  },
}));
