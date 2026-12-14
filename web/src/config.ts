/**
 * All runtime configuration in one place. Values come from .env.local
 * (see .env.example). Vite only exposes variables that start with VITE_.
 */
const env = import.meta.env;

const apiUrl = (env.VITE_API_URL ?? "").trim().replace(/\/+$/, "");

export const config = {
  /** FastAPI base URL, without a trailing slash. Empty string = no backend. */
  apiUrl,
  /** Demo mode: sample data, no real predictions. On when no backend is configured. */
  demoMode: apiUrl === "" || env.VITE_USE_DEMO === "true",
  maxUploadBytes: Number(env.VITE_MAX_UPLOAD_MB || 10) * 1024 * 1024,
  /** Smallest image side we accept; tiny images cannot be classified reliably. */
  minImageSide: 64,
  acceptedTypes: ["image/jpeg", "image/png", "image/webp"] as const,
  acceptedExtensions: [".jpg", ".jpeg", ".png", ".webp"] as const,
  githubUrl: (env.VITE_GITHUB_URL ?? "").trim(),
  contactEmail: (env.VITE_CONTACT_EMAIL ?? "").trim(),
};
