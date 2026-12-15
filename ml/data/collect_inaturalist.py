"""
Phase 9: collect photos of common Indian birds from iNaturalist.

WHAT THIS DOES
  1. Asks iNaturalist which bird species have the most research-grade
     (community-confirmed) observations in India, and takes the top N.
  2. For each species, downloads up to PER_SPECIES photos taken in India:
       - only Creative Commons licensed photos (credit kept in a manifest)
       - one photo per observation (different moments, not burst shots)
       - at most MAX_PER_OBSERVER observations from any one person
  3. Splits each species into train / validation / test BY OBSERVER: all of a
     person's photos go to the same split, so near-identical shots can never
     appear in both training and test (that would inflate test accuracy).
  4. Species already in the original 200 classes (matched by scientific name)
     are marked so their photos are added to that existing class.

OUTPUT (photos are NOT committed to git, like archive/)
  datasets/indian_birds/<class_name>/<photo_id>.jpg
  ml/data/indian_birds_manifest.csv   photo_id, class, split, licence, observer, url
  ml/data/indian_birds_species.json   chosen species, counts, overlap with the 200

Run from the project root (any Python 3.10+, no extra packages):
    py ml/data/collect_inaturalist.py                 # 100 species x 80 photos
    py ml/data/collect_inaturalist.py --species 20    # smaller test run
"""

import argparse
import csv
import json
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "datasets" / "indian_birds"
MANIFEST = ROOT / "ml" / "data" / "indian_birds_manifest.csv"
SPECIES_FILE = ROOT / "ml" / "data" / "indian_birds_species.json"
BIRDS_JSON = ROOT / "species" / "birds.json"

API = "https://api.inaturalist.org/v1"
USER_AGENT = "bird-species-dataset-script/0.1 (educational use)"
INDIA = 6681
LICENSES = "cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa"
SEED = 42
SPLITS = {"train": 0.70, "val": 0.15, "test": 0.15}


def get_json(path, params):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8"))
            time.sleep(1.0)   # iNaturalist asks for at most ~1 request per second
            return data
        except (urllib.error.URLError, TimeoutError) as e:
            wait = 10 * (attempt + 1)
            print(f"   {e}; retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"giving up on {url}")


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            dest.write_bytes(data)
            return True
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"   photo download failed ({e}), retry {attempt + 1}")
            time.sleep(5 * (attempt + 1))
    return False


def class_name_for(common):
    """'Indian Pond-Heron' -> 'Indian_Pond_Heron' (same style as archive/)."""
    return re.sub(r"[^A-Za-z0-9]+", "_", common).strip("_")


def split_by_observer(observations):
    """Assign whole observers to train/val/test so each split gets ~70/15/15."""
    by_user = defaultdict(list)
    for o in observations:
        by_user[o["user"]].append(o)
    users = sorted(by_user)
    random.Random(SEED).shuffle(users)
    total = len(observations)
    targets = {s: f * total for s, f in SPLITS.items()}
    filled = {s: 0 for s in SPLITS}
    for u in users:
        # Put this observer where the split is furthest below its target.
        split = max(SPLITS, key=lambda s: targets[s] - filled[s])
        for o in by_user[u]:
            o["split"] = split
        filled[split] += len(by_user[u])
    return observations


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--species", type=int, default=100)
    ap.add_argument("--per-species", type=int, default=80)
    ap.add_argument("--max-per-observer", type=int, default=3)
    args = ap.parse_args()

    existing = {}
    if BIRDS_JSON.exists():
        for b in json.loads(BIRDS_JSON.read_text(encoding="utf-8")):
            if b.get("scientific_name"):
                existing[b["scientific_name"]] = b["class_name"]

    print(f"1/3 most-observed bird species in India (top {args.species})")
    top = get_json("observations/species_counts", {
        "place_id": INDIA, "iconic_taxa": "Aves", "quality_grade": "research",
        "per_page": args.species,
    })["results"]

    species, rows = [], []
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("2/3 choosing photos and 3/3 downloading")
    for rank, item in enumerate(top, 1):
        t = item["taxon"]
        sci, common = t["name"], t.get("preferred_common_name") or t["name"]
        cls = existing.get(sci) or class_name_for(common)
        overlap = sci in existing

        # Fetch candidate observations (newest first), 200 per page.
        picked, per_user, page = [], defaultdict(int), 1
        while len(picked) < args.per_species and page <= 5:
            res = get_json("observations", {
                "taxon_id": t["id"], "place_id": INDIA, "quality_grade": "research",
                "photo_license": LICENSES, "photos": "true", "captive": "false",
                "per_page": 200, "page": page, "order_by": "id", "order": "desc",
            })
            if not res["results"]:
                break
            for o in res["results"]:
                photo = next((p for p in o.get("photos", []) if p.get("license_code")), None)
                user = (o.get("user") or {}).get("login")
                if not photo or not user or per_user[user] >= args.max_per_observer:
                    continue
                per_user[user] += 1
                picked.append({
                    "photo_id": photo["id"],
                    "url": photo["url"].replace("/square.", "/medium."),   # ~500 px
                    "license": photo["license_code"],
                    "user": user,
                    "observation": f"https://www.inaturalist.org/observations/{o['id']}",
                })
                if len(picked) >= args.per_species:
                    break
            page += 1

        split_by_observer(picked)
        folder = OUT_DIR / cls
        folder.mkdir(parents=True, exist_ok=True)
        # Photos come from iNaturalist's open-data bucket on AWS, which is made for
        # bulk access; a few parallel downloads keep this from taking hours.
        def fetch(p):
            dest = folder / f"{p['photo_id']}.jpg"
            return dest.exists() or download(p["url"], dest)
        with ThreadPoolExecutor(max_workers=6) as pool:
            done = list(pool.map(fetch, picked))
        ok = 0
        for p, success in zip(picked, done):
            if success:
                ok += 1
                rows.append({"photo_id": p["photo_id"], "class_name": cls, "scientific_name": sci,
                             "split": p["split"], "license": p["license"], "observer": p["user"],
                             "observation_url": p["observation"], "photo_url": p["url"]})
        counts = {s: sum(1 for p in picked if p["split"] == s) for s in SPLITS}
        species.append({"rank_in_india": rank, "class_name": cls, "scientific_name": sci,
                        "common_name": common, "inaturalist_taxon_id": t["id"],
                        "observations_in_india": item["count"], "photos": ok,
                        "observers": len(per_user), "splits": counts,
                        "already_in_original_200": overlap})
        print(f"  {rank:>3}. {common:32} {ok:>3} photos, {len(per_user):>3} observers"
              f"{'  (adds to existing class ' + cls + ')' if overlap else ''}")

        # Save progress after every species, so an interruption loses little.
        with MANIFEST.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        SPECIES_FILE.write_text(json.dumps(species, indent=1, ensure_ascii=False), encoding="utf-8")

    new = [s for s in species if not s["already_in_original_200"]]
    print(f"\n{len(species)} species, {len(rows)} photos. New classes: {len(new)}; "
          f"added to existing classes: {len(species) - len(new)}")


if __name__ == "__main__":
    main()
