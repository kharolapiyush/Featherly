"""
Species information for the 200 birds the model knows.

The data comes from species/birds.json, built by species/build_species_info.py
from Wikidata and Wikipedia (every profile lists its sources). It is small
(200 records), so it is loaded into memory once at startup. A PostgreSQL
database can replace this later without changing the API.
"""

import json
from pathlib import Path


class BirdStore:
    def __init__(self, path: Path):
        records = json.loads(path.read_text(encoding="utf-8"))
        self.by_id = {r["id"]: r for r in records}
        self.by_class = {r["class_name"]: r for r in records}
        self.ordered = sorted(records, key=lambda r: r["common_name"].lower())

    # ---- shapes from web/API_CONTRACT.md ----
    @staticmethod
    def summary(r: dict) -> dict:
        status = r.get("conservation_status") or {}
        return {
            "id": r["id"],
            "common_name": r["common_name"],
            "scientific_name": r.get("scientific_name") or "",
            "family": r.get("family") or "",
            "image_url": r.get("image_url"),
            "conservation_code": status.get("code"),
        }

    def detail(self, r: dict) -> dict:
        return {
            **self.summary(r),
            "order": r.get("order") or "",
            "native_names": [],
            "origin": None,
            "native_range": None,
            "introduced_range": None,
            "migration": r.get("migration"),
            "distribution": r.get("distribution"),
            "habitat": r.get("habitat"),
            "diet": r.get("diet"),
            "physical_characteristics": r.get("physical_characteristics"),
            "conservation_status": r.get("conservation_status"),
            "lifespan": r.get("lifespan"),
            "description": r.get("description"),
            "facts": [],
            "image_credit": r.get("image_credit"),
            "sources": r.get("sources", []),
            "range_geojson": None,
        }

    # ---- queries ----
    def page(self, items: list[dict], limit: int, offset: int) -> dict:
        return {"items": [self.summary(r) for r in items[offset:offset + limit]], "total": len(items)}

    def search(self, q: str) -> list[dict]:
        q = q.strip().lower()
        if not q:
            return self.ordered
        fields = ("common_name", "scientific_name", "family", "order", "class_name", "wikipedia_title")
        return [r for r in self.ordered if any(q in (r.get(f) or "").lower() for f in fields)]
