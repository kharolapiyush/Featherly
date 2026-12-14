"""
Predict the bird species in one or more images.

Run from the project root with the venv's python:
    python ml/prediction/predict.py path/to/bird.jpg
    python ml/prediction/predict.py img1.jpg img2.jpg --top 5
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from featherly_ml.predictor import BirdPredictor  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Identify the bird species in an image.")
    ap.add_argument("images", nargs="+", help="image file(s): JPG, PNG or WEBP")
    ap.add_argument("--top", type=int, default=3, help="how many predictions to show")
    ap.add_argument("--model-dir", default=None, help="folder with featherly_bird_model.keras")
    args = ap.parse_args()

    predictor = BirdPredictor(args.model_dir) if args.model_dir else BirdPredictor()
    print(f"Model {predictor.model_version}: {len(predictor.class_names)} species, "
          f"confidence threshold {predictor.threshold:.0%}\n")

    for image_path in args.images:
        path = Path(image_path)
        if not path.is_file():
            print(f"{image_path}: file not found\n")
            continue
        try:
            preds = predictor.predict_file(path, top_k=args.top)
        except Exception as err:  # noqa: BLE001
            print(f"{image_path}: could not read image ({err})\n")
            continue

        status = predictor.status(preds)
        best = preds[0]
        print(f"Image      : {path}")
        if status == "identified":
            print(f"Prediction : {best.common_name}  ({best.confidence:.1%} confidence)")
        else:
            print(f"Prediction : uncertain; best guess {best.common_name} ({best.confidence:.1%}), "
                  f"below the {predictor.threshold:.0%} threshold")
        print(f"Top {len(preds)}      :")
        for rank, p in enumerate(preds, start=1):
            print(f"   {rank}. {p.common_name:<32} {p.confidence:6.1%}")
        print()


if __name__ == "__main__":
    main()
