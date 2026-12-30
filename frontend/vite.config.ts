import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The port must stay equal to UI_ORIGIN in backend/app/main.py (exact CORS origin).
const local = { host: "127.0.0.1", port: 5173, strictPort: true };

export default defineConfig({ plugins: [react()], server: local, preview: local });
