import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig } from "vite";
import { compression } from "vite-plugin-compression2";
import { haRepoMetaPlugin } from "@faserf/ha-ui/vite-repo-meta";

const LOCAL_HA_UI = resolve(import.meta.dirname, "../../repo-template/frontend-template/ha-ui/dist/ha-ui/index.js");

export default defineConfig({
  base: "./",
  resolve: existsSync(LOCAL_HA_UI)
    ? {
        alias: {
          "@faserf/ha-ui": LOCAL_HA_UI,
        },
      }
    : undefined,
  build: {
    outDir: "../custom_components/rclone_backup/static/panel",
    emptyOutDir: true,
    target: "es2021",
    lib: {
      entry: "panel/src/index.ts",
      formats: ["es"],
      fileName: () => "rclone-backup-panel.js",
    },
    rollupOptions: {
      output: { chunkFileNames: "chunks/[name]-[hash].js" },
    },
  },
  plugins: [
    haRepoMetaPlugin(),
    compression({ algorithm: "gzip", exclude: [/\.(br|gz)$/] }),
    compression({ algorithm: "brotliCompress", exclude: [/\.(br|gz)$/] }),
  ],
});
