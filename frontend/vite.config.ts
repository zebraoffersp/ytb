import react from "@vitejs/plugin-react";
import { createReadStream, existsSync } from "node:fs";
import { basename, resolve } from "node:path";
import { defineConfig, type Connect, type Plugin } from "vite";

// The port must stay equal to UI_ORIGIN in backend/app/main.py (exact CORS origin).
const local = { host: "127.0.0.1", port: 5173, strictPort: true };

/** Serves the exported replay and cut (JSON only) from data/vs3 to the replay page on this machine. */
function replayData(): Plugin {
  const folder = resolve(import.meta.dirname, process.env.GENESIS_REPLAY_DIR ?? "../data/vs3");
  const serve: Connect.NextHandleFunction = (request, response, next) => {
    const path = request.url?.split("?")[0] ?? "";
    if (!path.startsWith("/replay-data/")) return next();
    const file = resolve(folder, basename(path));
    if (!file.endsWith(".json") || !existsSync(file)) {
      response.statusCode = 404;
      return response.end();
    }
    response.setHeader("Content-Type", "application/json");
    createReadStream(file).pipe(response);
  };
  return {
    name: "genesis-replay-data",
    configureServer: (server) => void server.middlewares.use(serve),
    configurePreviewServer: (server) => void server.middlewares.use(serve),
  };
}

export default defineConfig({
  plugins: [react(), replayData()],
  server: { ...local, fs: { allow: [".", "../production/series.json"] } },
  preview: local,
  build: { rollupOptions: { input: ["index.html", "replay.html"] } },
});
