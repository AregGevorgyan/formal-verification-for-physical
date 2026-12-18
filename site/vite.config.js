import { defineConfig } from "vite";
// Relative paths, so the build works from any folder (GitHub Pages included).
export default defineConfig({ base: "./", server: { fs: { allow: [".."] } }, build: { chunkSizeWarningLimit: 900 } });
