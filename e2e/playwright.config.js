import { defineConfig } from '@playwright/test'
// Runs the demo script against the real app: API on :8000 and web on :5173 must already be running (see README.md).
export default defineConfig({
  testDir: '.',
  timeout: 60_000,
  workers: 1,                       // one scripted story, in order
  reporter: [['list']],
  use: { baseURL: process.env.BASE_URL || 'http://localhost:5173', screenshot: 'only-on-failure', trace: 'retain-on-failure',
    launchOptions: process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {} },
})
