import { config } from "../config";
import type { BirdDetail, BirdSummary, Page } from "../types/bird";
import { getJson } from "./client";
import { demoGetBird, demoListBirds } from "./demo";

/** GET /birds (no query) or GET /birds/search?q=... */
export function listBirds(
  query = "",
  { limit = 48, offset = 0, signal }: { limit?: number; offset?: number; signal?: AbortSignal } = {},
): Promise<Page<BirdSummary>> {
  if (config.demoMode) return demoListBirds(query);

  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  const q = query.trim();
  if (q) {
    params.set("q", q);
    return getJson(`/birds/search?${params}`, signal);
  }
  return getJson(`/birds?${params}`, signal);
}

/** GET /birds/{id} */
export function getBird(id: number, signal?: AbortSignal): Promise<BirdDetail> {
  if (config.demoMode) return demoGetBird(id);
  return getJson(`/birds/${id}`, signal);
}
