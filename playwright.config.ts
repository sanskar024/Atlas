import { defineConfig } from "@playwright/test";
export default defineConfig({
  timeout: 60000,
  use: { channel: "chrome", baseURL: "http://127.0.0.1:8143" },
  webServer: {
    command:
      "uv run --no-sync uvicorn atlas.api:app --port 8143 --no-access-log",
    url: "http://127.0.0.1:8143/smoke",
  },
});
