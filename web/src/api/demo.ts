/**
 * DEMO MODE ONLY.
 *
 * Used when no backend is configured (VITE_API_URL is empty) so the UI can
 * be developed and reviewed before the ML model exists. Nothing here looks
 * at the image: "predictions" are sample records with is_demo = true, and
 * the UI labels them as demo data. Once the FastAPI backend is running,
 * set VITE_API_URL and this file is no longer used.
 */
import type { BirdDetail, BirdSummary, Page, PredictResponse } from "../types/bird";
import { DEMO_BIRDS } from "../data/demoBirds";
import { ApiError } from "./client";
import type { PredictOptions } from "./predict";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

function toSummary(b: BirdDetail): BirdSummary {
  const { id, common_name, scientific_name, family, image_url, conservation_code } = b;
  return { id, common_name, scientific_name, family, image_url, conservation_code };
}

export async function demoPredict(file: File, options: PredictOptions): Promise<PredictResponse> {
  options.onProcessing?.();
  await wait(1400);
  if (options.signal?.aborted) throw new DOMException("Cancelled", "AbortError");

  // Pick sample birds from the file size so different files show different
  // layouts. This is NOT an identification.
  const start = file.size % DEMO_BIRDS.length;
  const picks = [0, 1, 2].map((i) => DEMO_BIRDS[(start + i) % DEMO_BIRDS.length]);
  const sampleConfidences = [0.82, 0.11, 0.04];

  return {
    status: "identified",
    predictions: picks.map((b, i) => ({
      bird_id: b.id,
      class_name: b.common_name.toUpperCase(),
      common_name: b.common_name,
      scientific_name: b.scientific_name,
      confidence: sampleConfidences[i],
    })),
    bird: picks[0],
    model_version: "demo",
    is_demo: true,
  };
}

export async function demoListBirds(query: string): Promise<Page<BirdSummary>> {
  await wait(250);
  const q = query.trim().toLowerCase();
  const items = DEMO_BIRDS.filter(
    (b) =>
      !q ||
      b.common_name.toLowerCase().includes(q) ||
      b.scientific_name.toLowerCase().includes(q) ||
      b.family.toLowerCase().includes(q) ||
      b.native_names.some((n) => n.name.toLowerCase().includes(q)),
  ).map(toSummary);
  return { items, total: items.length };
}

export async function demoGetBird(id: number): Promise<BirdDetail> {
  await wait(200);
  const bird = DEMO_BIRDS.find((b) => b.id === id);
  if (!bird) throw new ApiError("No bird with this id.", 404);
  return bird;
}
