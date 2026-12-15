# Avestra API contract (what the website expects)

The website talks to the FastAPI backend (Phase 8) only through these
endpoints. TypeScript shapes live in `src/types/bird.ts`; keep the two in
sync. All responses are JSON. Errors use FastAPI's standard
`{"detail": "human-readable message"}`; the website shows `detail` to the user.

The backend must allow the website's origin with CORS
(e.g. `http://localhost:5173` in development).

## POST /predict

`multipart/form-data` with one field, `file` (JPG, PNG or WEBP).

```json
{
  "status": "identified",
  "predictions": [
    { "bird_id": 2, "class_name": "HOUSE SPARROW", "common_name": "House Sparrow",
      "scientific_name": "Passer domesticus", "confidence": 0.91 },
    { "bird_id": 7, "class_name": "...", "common_name": "...", "scientific_name": "...", "confidence": 0.05 },
    { "bird_id": null, "class_name": "...", "common_name": "...", "scientific_name": null, "confidence": 0.02 }
  ],
  "bird": { "...": "full BirdDetail of predictions[0], see GET /birds/{id}" },
  "model_version": "efficientnetb0-2027-01-10"
}
```

| status | meaning | `bird` |
|---|---|---|
| `identified` | top confidence ≥ threshold | BirdDetail |
| `uncertain` | top confidence below threshold | `null` |
| `unrecognized` | not a known species / no bird | `null`, `predictions` may be `[]` |

The confidence threshold is decided **on the backend** (one place, used by both the
website and the Android app) and chosen from validation data in Phase 6.

Errors: `400` invalid or corrupt image, `413` file too large, `415` unsupported type,
`503` model not loaded.

## GET /birds?limit=48&offset=0

```json
{ "items": [BirdSummary, ...], "total": 525 }
```

`BirdSummary`: `id, common_name, scientific_name, family, image_url, conservation_code`.

## GET /birds/search?q=myna&limit=48&offset=0

Same shape as `GET /birds`. Should match common name, scientific name,
family and native names (case-insensitive).

## GET /birds/{id}

`BirdDetail` = BirdSummary plus:

```
order, native_names[{name, script_name, language, region}],
origin, native_range, introduced_range, migration, distribution,
habitat, diet, physical_characteristics,
conservation_status{code, assessed, source}, lifespan{typical_years, max_recorded_years, text, source},
description, facts[],
image_credit, sources[{name, url}], range_geojson
```

Any text field may be `null`; the page hides empty sections. `image_url` may be
relative (`/static/birds/2.jpg`); the website prefixes it with `VITE_API_URL`.
`404` if the id does not exist.

## Not used yet

`GET /history` and favourites endpoints: the website currently keeps history
and favourites in the browser (`src/hooks/useLocalStore.ts`). They move to
the backend once user accounts exist.
