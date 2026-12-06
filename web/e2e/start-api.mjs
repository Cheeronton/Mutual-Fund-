// Starts the API on port 8001 with a fresh SAMPLE database, for Playwright.
// Usage: node e2e/start-api.mjs   (E2E_PYTHON picks the Python interpreter; default "python")
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const python = process.env.E2E_PYTHON || "python";
const apiDir = resolve(import.meta.dirname, "..", "..", "api");
const db = join(mkdtempSync(join(tmpdir(), "overlap-e2e-")), "sample.db").replaceAll("\\", "/");
const url = `sqlite:///${db}`;
const env = {
  ...process.env,
  DATABASE_URL: url,
  WEB_ORIGINS: process.env.E2E_WEB_ORIGINS || "http://localhost:3100",
  RATE_LIMIT_DEFAULT: "1000/minute",
  APP_ENV: "test",
};

const seed = spawnSync(python, ["-m", "overlap_api.sample", "--database-url", url], {
  cwd: apiDir,
  env,
  stdio: "inherit",
});
if (seed.status !== 0) process.exit(seed.status ?? 1);

const api = spawn(python, ["-m", "uvicorn", "overlap_api.main:app", "--port", "8001"], {
  cwd: apiDir,
  env,
  stdio: "inherit",
});
const stop = () => api.kill();
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
api.on("exit", (code) => process.exit(code ?? 0));
