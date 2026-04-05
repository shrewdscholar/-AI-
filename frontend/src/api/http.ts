import axios from "axios";
import { useAuthStore } from "@/stores/auth";

const base = import.meta.env.VITE_API_BASE || "";

export const http = axios.create({
  baseURL: base ? `${base}/api` : "/api",
});

http.interceptors.request.use((config) => {
  const auth = useAuthStore();
  if (auth.token) {
    config.headers.Authorization = `Bearer ${auth.token}`;
  }
  return config;
});

/** WebSocket 根地址（与 Vite 代理 /ws 或直连后端一致） */
export function wsBaseUrl(): string {
  if (import.meta.env.VITE_API_BASE) {
    return import.meta.env.VITE_API_BASE.replace(/^http/, "ws");
  }
  const loc = window.location;
  const proto = loc.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${loc.host}`;
}

/** 静态资源路径（如 /uploads/xxx.jpg）转为可访问 URL */
export function publicFileUrl(path: string): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  const b = import.meta.env.VITE_API_BASE || "";
  return b ? `${b.replace(/\/$/, "")}${path}` : path;
}
