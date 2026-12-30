export default {
  testDir: "e2e",
  use: { baseURL: "http://127.0.0.1:5173", trace: "off" },
  webServer: [
    {
      command:
        "cd .. && backend/.venv/bin/uvicorn televox.api:app --host 127.0.0.1",
      url: "http://127.0.0.1:8000/health/ready",
    },
    { command: "npm run dev", url: "http://127.0.0.1:5173" },
  ],
};
