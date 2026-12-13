import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "e2e",
  timeout: 60000,
  workers: 1,
  use: {
    baseURL: "http://localhost:3217",
    reducedMotion: "reduce",
    screenshot: "only-on-failure",
  },
  webServer: [
    {
      command: "uv run python e2e_server.py",
      cwd: "../api",
      url: "http://127.0.0.1:8123/api/v1/health",
      timeout: 90000,
    },
    {
      command: "npm run dev -- -p 3217",
      env: { API_ORIGIN: "http://127.0.0.1:8123", E2E: "1" },
      url: "http://localhost:3217",
      timeout: 120000,
    },
  ],
});
