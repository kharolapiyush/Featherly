"""
Phase 1 - Script 2: Files, folders and JSON.

Concepts: pathlib, creating/listing folders, reading/writing JSON,
counting images per class (the first step of checking a dataset).

Image datasets are usually stored as one folder per class:

    dataset/
      train/
        HOUSE SPARROW/  img1.jpg  img2.jpg ...
        COMMON MYNA/    ...
      valid/ ...
      test/  ...

Run:  py ml/phase1_python_basics/02_files_and_json.py
"""

import json
import shutil
from pathlib import Path

# Path(__file__) is this script; .parent is the folder it lives in.
HERE = Path(__file__).parent
DEMO_DIR = HERE / "demo_dataset"          # "/" joins paths on any OS

# ---------------------------------------------------------------
# 1. Build a tiny fake dataset (empty files) so we have something to scan
# ---------------------------------------------------------------
fake_counts = {"COMMON MYNA": 4, "HOUSE SPARROW": 6, "INDIAN PEAFOWL": 2}

if DEMO_DIR.exists():
    shutil.rmtree(DEMO_DIR)               # start fresh every run

for class_name, count in fake_counts.items():
    class_dir = DEMO_DIR / "train" / class_name
    class_dir.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        (class_dir / f"{i:03d}.jpg").touch()   # creates an empty file

print("=== 1. Fake dataset created at ===")
print(DEMO_DIR)

# ---------------------------------------------------------------
# 2. Scan the folders: which classes exist, how many images each?
# ---------------------------------------------------------------
train_dir = DEMO_DIR / "train"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

counts = {}
for class_dir in sorted(train_dir.iterdir()):      # sorted -> stable order
    if class_dir.is_dir():
        images = [p for p in class_dir.iterdir()
                  if p.suffix.lower() in IMAGE_EXTENSIONS]
        counts[class_dir.name] = len(images)

print("\n=== 2. Images per class ===")
for name, n in counts.items():
    bar = "#" * n
    print(f"{name:<15} {n:>3}  {bar}")

# A big gap between the largest and smallest class = "class imbalance".
# We will check this on the real dataset in Phase 4.
print(f"Smallest class: {min(counts.values())}, largest: {max(counts.values())}")

# ---------------------------------------------------------------
# 3. Save and reload class names as JSON
# ---------------------------------------------------------------
# The model only outputs numbers (index 0, 1, 2 ...). class_names.json is
# the "translation table" from index -> name. The ORDER must match the
# order used during training, or every prediction will be mislabelled.
class_names = list(counts.keys())
json_path = DEMO_DIR / "class_names.json"

with open(json_path, "w", encoding="utf-8") as f:
    json.dump(class_names, f, indent=2)

with open(json_path, "r", encoding="utf-8") as f:
    loaded = json.load(f)

print("\n=== 3. class_names.json round trip ===")
print(json_path.read_text(encoding="utf-8"))
print("Index 1 means:", loaded[1])
print("Saved == loaded?", class_names == loaded)
