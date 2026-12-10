import { fileURLToPath } from "node:url";
import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:8788";

export default defineConfig({
  testDir: "./tests",
  reporter: "list",
  use: { baseURL, browserName: "chromium" },
  webServer: {
    cwd: fileURLToPath(new URL("../backend/", import.meta.url)),
    command: "uv run --locked pywrangler dev --local --ip 127.0.0.1 --port 8788 "
      + "--persist-to .wrangler/integration-tests",
    url: `${baseURL}/health`,
    timeout: 180_000,
    stdout: "pipe",
    stderr: "pipe",
  },
});
