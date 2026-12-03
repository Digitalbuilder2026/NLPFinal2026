// Docs: https://playwright.dev/docs/test-webserver , https://playwright.dev/docs/test-configuration
// Browsers: preinstalled (PLAYWRIGHT_BROWSERS_PATH); never run `playwright install` here.
// Override the binary with PW_CHROMIUM_PATH=/path/to/chrome. Override the site with BASE_URL (e.g. deploy preview);
// when BASE_URL is set, no local web server is started.
import { defineConfig, devices } from "@playwright/test";

const BASE_URL = process.env.BASE_URL || "http://127.0.0.1:4173";
const local = !process.env.BASE_URL;

export default defineConfig({
  testDir: "./specs",
  timeout: 120_000, // first model/Pyodide load is slow
  expect: { timeout: 15_000 },
  retries: 0,
  workers: 1, // one browser at a time: models/Pyodide are memory-hungry (4 CPU / 15 GB box)
  reporter: [["list"]],
  use: {
    baseURL: BASE_URL,
    serviceWorkers: "block", // service workers can hide requests from network events
    trace: "off",
    screenshot: "only-on-failure",
    launchOptions: process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : {},
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: local
    ? {
        // Needs `npm --prefix web run build` first (web/dist). Reuses a running preview server.
        command: "npm --prefix ../../web run preview",
        url: "http://127.0.0.1:4173",
        reuseExistingServer: true,
        timeout: 120_000,
      }
    : undefined,
});
