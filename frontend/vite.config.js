import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // `npm run build` puts the finished page in dist/, which backend/app.py serves.
  // `npm run dev` passes API requests on to backend/app.py, which must also be running.
  server: { proxy: { "/api": "http://127.0.0.1:5050" } },
});
