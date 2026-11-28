import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/logout": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/knowledge_base": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/academy/collect": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/academy/follow": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/academy/unfollow": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/academy/comment": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/admin/academy/remove": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/admin/academy/comment": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/doctor_profile": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/accept_patient": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/approve_doctor": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/apply_doctor": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/share_report": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/assessment": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/copilot": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/request_bind": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/save_note": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      },
      "/update_patient_profile": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: "dist",
    sourcemap: false
  }
});
