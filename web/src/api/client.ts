import { config } from "../config";

/** An error with a message that is safe to show to the user. */
export class ApiError extends Error {
  status: number | null;
  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function apiUrl(path: string): string {
  return `${config.apiUrl}${path}`;
}

/** Turn a relative image path from the backend into a full URL. */
export function resolveImageUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  if (/^(https?:|data:|blob:)/.test(url)) return url;
  return apiUrl(url.startsWith("/") ? url : `/${url}`);
}

/**
 * FastAPI puts error details in `detail`. It is a string for HTTPException
 * and a list of objects for validation errors (422).
 */
export function readErrorDetail(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  }
  return fallback;
}

export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path), { signal, headers: { Accept: "application/json" } });
  } catch (err) {
    if ((err as Error).name === "AbortError") throw err;
    throw new ApiError("Can't reach the Avestra server. Check that the backend is running.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(readErrorDetail(body, `Request failed (${response.status}).`), response.status);
  }
  return body as T;
}
