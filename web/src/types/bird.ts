/**
 * Shapes of the data exchanged with the FastAPI backend.
 * The backend (Phase 8) must return exactly these fields; see
 * web/API_CONTRACT.md for the full contract.
 */

export interface NativeName {
  name: string;
  language: string;
  /** Script form, e.g. Devanagari, when it differs from `name`. */
  script_name?: string | null;
  region?: string | null;
}

export interface Source {
  name: string;
  url?: string | null;
}

/** IUCN Red List categories. */
export type ConservationCode = "LC" | "NT" | "VU" | "EN" | "CR" | "EW" | "EX" | "DD" | "NE";

export interface ConservationStatus {
  code: ConservationCode;
  /** Year or date of the assessment, when known. */
  assessed?: string | null;
}

/** Lifespan in years. Either value may be missing; never estimated. */
export interface Lifespan {
  /** Typical life expectancy, when a source gives one. */
  typical_years?: number | null;
  /** Oldest individual on record (e.g. from ring recoveries). */
  max_recorded_years?: number | null;
  /** Where that record comes from: "wild", "captivity" or "unknown". */
  max_recorded_in?: string | null;
  /** A sentence about lifespan quoted from the source article. */
  text?: string | null;
  source?: string | null;
}

/** Light-weight record used in lists, the gallery and favourites. */
export interface BirdSummary {
  id: number;
  common_name: string;
  scientific_name: string;
  family: string;
  image_url?: string | null;
  conservation_code?: ConservationCode | null;
}

/** Full profile returned by GET /birds/{id}. */
export interface BirdDetail extends BirdSummary {
  order: string;
  native_names: NativeName[];
  origin: string | null;
  native_range: string | null;
  introduced_range: string | null;
  migration: string | null;
  distribution: string | null;
  habitat: string | null;
  diet: string | null;
  physical_characteristics: string | null;
  conservation_status: ConservationStatus | null;
  lifespan?: Lifespan | null;
  description: string | null;
  facts: string[];
  image_credit?: string | null;
  sources: Source[];
  /** GeoJSON geometry of the range. Only present when verified data exists. */
  range_geojson?: unknown | null;
}

export interface Prediction {
  /** Database id of the species, or null if the class is not in the database yet. */
  bird_id: number | null;
  class_name: string;
  common_name: string;
  scientific_name: string | null;
  /** 0.0 - 1.0 */
  confidence: number;
}

/**
 * identified   - top prediction is above the backend's confidence threshold
 * uncertain    - a bird, probably, but the model is not confident
 * unrecognized - the image does not look like any known species (or no bird)
 */
export type PredictStatus = "identified" | "uncertain" | "unrecognized";

export interface PredictResponse {
  status: PredictStatus;
  /** Top predictions, highest confidence first (usually 3). */
  predictions: Prediction[];
  /** Full details of the top prediction when status is "identified". */
  bird: BirdDetail | null;
  model_version: string;
  /** True only for frontend demo data. The real backend never sets this. */
  is_demo?: boolean;
}

export interface Page<T> {
  items: T[];
  total: number;
}
