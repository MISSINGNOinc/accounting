import { getAuthToken } from "./authHeader";
import { getProjectIdForHeader } from "./projectHeader";

/**
 * API client for film production accounting backend.
 * Sends Authorization Bearer when logged in and X-Project-Id when a project is selected.
 * Base URL: use VITE_API_BASE if set (e.g. http://localhost:8000/accounting), else
 * derive from current location so the app works when served at /accounting or any subpath.
 */
const getBase = (): string => {
  if (typeof window === "undefined") return "";
  const envBase = typeof import.meta !== "undefined" && import.meta.env?.VITE_API_BASE;
  if (envBase && typeof envBase === "string") return envBase.replace(/\/$/, "");
  const pathname = window.location.pathname || "";
  const match = pathname.match(/^(.*\/accounting)/);
  const prefix = match ? match[1] : "/accounting";
  return `${window.location.origin}${prefix}`;
};

export const apiBase = () => `${getBase()}/api`;

function buildHeaders(overrides?: HeadersInit): Record<string, string> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(overrides as Record<string, string>),
  };
  const token = getAuthToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const projectId = getProjectIdForHeader();
  if (projectId) {
    headers["X-Project-Id"] = projectId;
  }
  return headers;
}

export async function api<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const url = `${apiBase()}${path.startsWith("/") ? path : `/${path}`}`;
  const res = await fetch(url, {
    ...options,
    headers: buildHeaders(options?.headers),
  });
  if (!res.ok) {
    const text = await res.text();
    let detail = text;
    try {
      const j = JSON.parse(text);
      detail = j.detail ?? text;
    } catch {
      // use text as is
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const apiGet = <T>(path: string) => api<T>(path, { method: "GET" });
export const apiPost = <T>(path: string, body?: unknown) =>
  api<T>(path, { method: "POST", body: body ? JSON.stringify(body) : undefined });
export const apiPatch = <T>(path: string, body: unknown) =>
  api<T>(path, { method: "PATCH", body: JSON.stringify(body) });
export const apiDelete = (path: string) =>
  api<void>(path, { method: "DELETE" });

/** Fetch a CSV from the API and trigger a file download. Uses auth and project headers. */
export async function downloadCsv(path: string, filename: string): Promise<void> {
  const url = `${apiBase()}${path.startsWith("/") ? path : `/${path}`}`;
  const res = await fetch(url, { method: "GET", headers: buildHeaders() });
  if (!res.ok) throw new Error(await res.text());
  const blob = await res.blob();
  const href = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = href;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(href);
}
