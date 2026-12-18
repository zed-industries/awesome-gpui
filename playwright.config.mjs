import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:8140/awesome-gpui/";
const phone = { isMobile: true, hasTouch: true, colorScheme: "dark" };

export default defineConfig({
  testDir: "tests",
  workers: 3,
  webServer: {
    command: "npm run preview -- --base /awesome-gpui/ --host 127.0.0.1 --port 8140 --strictPort --bypass-lock",
    url: baseURL,
  },
  use: { baseURL },
  projects: [
    { name: "desktop", use: { browserName: "chromium" } },
    { name: "phone", use: { ...phone, viewport: { width: 375, height: 812 } } },
    { name: "landscape", use: { ...phone, viewport: { width: 667, height: 375 } } },
    { name: "firefox", use: { browserName: "firefox" } },
    { name: "webkit", use: { browserName: "webkit" } },
  ],
});
