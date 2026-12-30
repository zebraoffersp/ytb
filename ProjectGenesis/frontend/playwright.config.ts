import { defineConfig } from "@playwright/test";

// Uses the Edge build already installed on Windows; no browser download.
export default defineConfig({
  testDir: "tests",
  outputDir: "../artifacts/playwright",
  reporter: "list",
  use: { baseURL: "http://127.0.0.1:5173", channel: "msedge" },
  webServer: [
    {
      command:
        "..\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --workers 1 --app-dir ..\\backend",
      url: "http://127.0.0.1:8765/api/v1/health",
      reuseExistingServer: false,
    },
    { command: "npm.cmd exec vite preview", url: "http://127.0.0.1:5173", reuseExistingServer: false },
  ],
});
