"""
Phase 4 - Step 1: Inspect and validate the image dataset BEFORE training.

Checks:
  * number of species (classes) in Train and Test
  * image counts per split and per class
  * file formats, colour modes and image sizes
  * corrupted / unreadable files
  * classes missing from one split
  * class imbalance
  * exact duplicate images shared between Train and Test (data leakage)

The dataset is only READ, never modified.

Run from the project root:
    py ml/data/inspect_dataset.py
    py ml/data/inspect_dataset.py --data-dir archive --report ml/data/dataset_report.json
"""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}


def scan_split(split_dir: Path):
    """Return {class_name: [image paths]} plus a list of non-image files."""
    classes = {}
    other_files = []
    for class_dir in sorted(p for p in split_dir.iterdir() if p.is_dir()):
        images = []
        for f in sorted(class_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS:
                images.append(f)
            elif f.is_file():
                other_files.append(f)
        classes[class_dir.name] = images
    return classes, other_files


def check_image(path: Path):
    """Open and fully decode one image. Returns (info dict, error or None)."""
    try:
        with Image.open(path) as img:
            fmt, mode, size = img.format, img.mode, img.size
            img.load()  # forces a full decode; catches truncated files
        return {"format": fmt, "mode": mode, "size": size}, None
    except Exception as err:  # noqa: BLE001 - we want to report any failure
        return None, f"{type(err).__name__}: {err}"


def file_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="archive")
    parser.add_argument("--report", default="ml/data/dataset_report.json")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    splits = {}
    for name in ("Train", "Test"):
        split_dir = data_dir / name
        if not split_dir.is_dir():
            raise SystemExit(f"Missing folder: {split_dir}")
        splits[name], others = scan_split(split_dir)
        if others:
            print(f"[{name}] {len(others)} non-image files, e.g. {others[:3]}")

    train, test = splits["Train"], splits["Test"]

    # ---------------- classes ----------------
    only_train = sorted(set(train) - set(test))
    only_test = sorted(set(test) - set(train))
    empty = sorted(c for s in splits.values() for c, imgs in s.items() if not imgs)

    # ---------------- every image ----------------
    formats, modes = Counter(), Counter()
    widths, heights = [], []
    corrupted = []
    hashes = defaultdict(list)  # md5 -> [(split, path)]
    total = sum(len(v) for s in splits.values() for v in s.values())
    done = 0
    for split_name, classes in splits.items():
        for cls, paths in classes.items():
            for p in paths:
                info, err = check_image(p)
                if err:
                    corrupted.append({"path": str(p), "error": err})
                else:
                    formats[info["format"]] += 1
                    modes[info["mode"]] += 1
                    widths.append(info["size"][0])
                    heights.append(info["size"][1])
                hashes[file_hash(p)].append((split_name, cls, str(p)))
                done += 1
                if done % 2000 == 0:
                    print(f"  checked {done}/{total} images...")

    # duplicates
    cross_split_dupes = [v for v in hashes.values() if len({s for s, _, _ in v}) > 1]
    within_dupes = [v for v in hashes.values() if len(v) > 1 and len({s for s, _, _ in v}) == 1]

    # ---------------- imbalance ----------------
    train_counts = {c: len(v) for c, v in train.items()}
    test_counts = {c: len(v) for c, v in test.items()}
    tc = sorted(train_counts.values())
    imbalance_ratio = tc[-1] / tc[0] if tc and tc[0] else float("inf")

    # ---------------- print summary ----------------
    def stats(xs):
        xs = sorted(xs)
        return f"min {xs[0]}, median {xs[len(xs)//2]}, max {xs[-1]}"

    print("\n================ DATASET SUMMARY ================")
    print(f"Dataset folder       : {data_dir.resolve()}")
    print(f"Species in Train     : {len(train)}")
    print(f"Species in Test      : {len(test)}")
    print(f"Images in Train      : {sum(train_counts.values())}")
    print(f"Images in Test       : {sum(test_counts.values())}")
    print(f"Total images         : {total}")
    print(f"Only in Train        : {only_train or 'none'}")
    print(f"Only in Test         : {only_test or 'none'}")
    print(f"Empty class folders  : {empty or 'none'}")
    print(f"Corrupted/unreadable : {len(corrupted)}")
    for c in corrupted[:10]:
        print(f"    {c['path']}  ->  {c['error']}")
    print(f"File formats         : {dict(formats)}")
    print(f"Colour modes         : {dict(modes)}  (non-RGB will be converted to RGB)")
    print(f"Image width (px)     : {stats(widths)}")
    print(f"Image height (px)    : {stats(heights)}")
    print(f"Train imgs per class : {stats(tc)}  (imbalance ratio max/min = {imbalance_ratio:.2f})")
    print(f"Test imgs per class  : {stats(list(test_counts.values()))}")
    print(f"Train/Test duplicate files (leakage): {len(cross_split_dupes)}")
    print(f"Duplicates within one split         : {len(within_dupes)}")

    smallest = sorted(train_counts.items(), key=lambda kv: kv[1])[:5]
    largest = sorted(train_counts.items(), key=lambda kv: -kv[1])[:5]
    print(f"Fewest Train images  : {smallest}")
    print(f"Most Train images    : {largest}")
    print("=================================================")

    report = {
        "data_dir": str(data_dir),
        "num_classes_train": len(train),
        "num_classes_test": len(test),
        "train_images": sum(train_counts.values()),
        "test_images": sum(test_counts.values()),
        "classes_only_in_train": only_train,
        "classes_only_in_test": only_test,
        "empty_class_folders": empty,
        "corrupted": corrupted,
        "formats": dict(formats),
        "modes": dict(modes),
        "train_counts": train_counts,
        "test_counts": test_counts,
        "imbalance_ratio": imbalance_ratio,
        "cross_split_duplicates": cross_split_dupes,
        "within_split_duplicates": within_dupes,
    }
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Full report saved to {args.report}")


if __name__ == "__main__":
    main()
