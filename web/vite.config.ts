import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The backend's CORS allow-list is exactly http://localhost:3000 and
// http://localhost:5173 (backend/app/main.py). Keep the host as "localhost"
// (not 127.0.0.1) and the port at 5173, or browser requests will be blocked.
export default defineConfig({
  plugins: [react()],
  server: { host: "localhost", port: 5173, strictPort: true },
  // TensorFlow.js (~730 kB) is a lazy chunk loaded only when item recognition is used.
  build: { chunkSizeWarningLimit: 800 },
});
