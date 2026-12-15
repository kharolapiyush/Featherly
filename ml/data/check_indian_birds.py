"""
Phase 9: quality checks on the downloaded Indian bird photos.

Checks every photo listed in ml/data/indian_birds_manifest.csv:
  - the file exists, opens, and is at least 64 px on each side
  - no photo appears twice (same picture uploaded by two observations):
    compared with a "difference hash", a 64-bit fingerprint that survives
    resizing and re-compression
  - no Indian photo duplicates an image in archive/Test (that would leak test
    images into training)

Writes ml/data/indian_birds_excluded.json (photos the training script skips)
and prints a summary. Nothing is deleted.

Run from the project root with the venv's python:
    python ml/data/check_indian_birds.py
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "ml" / "data" / "indian_birds_manifest.csv"
PHOTOS = ROOT / "datasets" / "indian_birds"
ARCHIVE_TEST = ROOT / "archive" / "Test"
EXCLUDED = ROOT / "ml" / "data" / "indian_birds_excluded.json"
MIN_SIDE = 64


def dhash(img, size=8):
    """Difference hash: compare neighbouring pixels of a 9x8 greyscale thumbnail."""
    g = img.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    px = list(g.get_flattened_data() if hasattr(g, "get_flattened_data") else g.getdata())
    bits = 0
    for row in range(size):
        for col in range(size):
            left, right = px[row * (size + 1) + col], px[row * (size + 1) + col + 1]
            bits = (bits << 1) | (left > right)
    return bits


def main():
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    excluded, hashes = {}, defaultdict(list)

    for r in rows:
        path = PHOTOS / r["class_name"] / f"{r['photo_id']}.jpg"
        try:
            with Image.open(path) as im:
                im.load()
                if min(im.size) < MIN_SIDE:
                    excluded[r["photo_id"]] = f"too small {im.size}"
                    continue
                hashes[dhash(im)].append(r)
        except Exception as e:  # noqa: BLE001
            excluded[r["photo_id"]] = f"unreadable: {e}"

    # Same picture more than once: keep the first, exclude the rest.
    dup_groups = 0
    for group in hashes.values():
        if len(group) > 1:
            dup_groups += 1
            for r in group[1:]:
                excluded[r["photo_id"]] = f"duplicate of photo {group[0]['photo_id']}"

    # Any Indian photo identical to a test image of the original dataset?
    test_hashes = {}
    for f in ARCHIVE_TEST.rglob("*.jpg"):
        with Image.open(f) as im:
            test_hashes[dhash(im)] = f"{f.parent.name}/{f.name}"
    leaks = 0
    for h, group in hashes.items():
        if h in test_hashes:
            for r in group:
                leaks += 1
                excluded[r["photo_id"]] = f"same image as archive/Test/{test_hashes[h]}"

    EXCLUDED.write_text(json.dumps(excluded, indent=1), encoding="utf-8")
    kept = len(rows) - len(excluded)
    by_split = defaultdict(int)
    for r in rows:
        if r["photo_id"] not in excluded:
            by_split[r["split"]] += 1
    print(f"photos in manifest: {len(rows)}")
    print(f"excluded: {len(excluded)}  (duplicate groups: {dup_groups}, matches with archive/Test: {leaks})")
    for reason in sorted({v.split(' ')[0] for v in excluded.values()}):
        print(f"  {reason}: {sum(1 for v in excluded.values() if v.startswith(reason))}")
    print(f"kept: {kept}  by split: {dict(by_split)}")
    print(f"wrote {EXCLUDED}")


if __name__ == "__main__":
    main()
