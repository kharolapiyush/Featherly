"""
Phase 6: Evaluate the trained model on the held-out TEST set.

The Test folder was never used for training or for choosing settings.
This script:
  * computes test accuracy and top-3 accuracy
  * prints a classification report (precision, recall, F1 per species)
  * saves a confusion matrix (PNG + CSV) and the most-confused species pairs
  * plots training / validation accuracy and loss curves
  * picks a confidence threshold using the VALIDATION split (not the test
    set), then reports how that threshold behaves on the test set
  * adds the results to ml/models/model_metadata.json

Run from the project root with the venv's python:
    python ml/evaluation/evaluate_model.py
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # save figures to files; no window needed
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import tensorflow as tf  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)

ML_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_DIR))
sys.path.insert(0, str(ML_DIR / "training"))
from featherly_ml.preprocessing import decode_and_resize  # noqa: E402
from train_bird_model import list_dataset  # noqa: E402  (same seed -> same validation split)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def make_eval_dataset(paths, batch_size=32):
    ds = tf.data.Dataset.from_tensor_slices(paths)
    ds = ds.map(lambda p: decode_and_resize(tf.io.read_file(p)), num_parallel_calls=tf.data.AUTOTUNE)
    return ds.batch(batch_size).prefetch(tf.data.AUTOTUNE)


def list_test_set(test_dir: Path, class_names):
    index = {name: i for i, name in enumerate(class_names)}
    folders = sorted(p.name for p in test_dir.iterdir() if p.is_dir())
    unknown = [f for f in folders if f not in index]
    if unknown:
        raise SystemExit(f"Test folders not in class_names.json: {unknown}")
    paths, labels = [], []
    for name in folders:
        for f in sorted((test_dir / name).iterdir()):
            if f.suffix.lower() in IMAGE_EXTENSIONS:
                paths.append(str(f))
                labels.append(index[name])
    return paths, np.array(labels)


def threshold_table(probs, labels, thresholds):
    """For each threshold: share of images accepted, and accuracy on those."""
    conf = probs.max(axis=1)
    correct = probs.argmax(axis=1) == labels
    rows = []
    for t in thresholds:
        accepted = conf >= t
        rows.append({
            "threshold": t,
            "coverage": float(accepted.mean()),
            "accuracy_when_accepted": float(correct[accepted].mean()) if accepted.any() else None,
        })
    return rows


def plot_history(history, out_path: Path):
    epochs = range(1, len(history["loss"]) + 1)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, metric, title in [(axes[0], "accuracy", "Accuracy"), (axes[1], "loss", "Loss")]:
        ax.plot(epochs, history[metric], label="training", color="#1f4d3a")
        ax.plot(epochs, history[f"val_{metric}"], label="validation", color="#2f6f99")
        if "finetune" in history.get("stage", []):
            start = history["stage"].index("finetune") + 1
            ax.axvline(start - 0.5, color="#999", linestyle="--", linewidth=1)
            ax.text(start - 0.4, ax.get_ylim()[1], " fine-tuning starts", va="top", fontsize=8, color="#666")
        ax.set_title(title)
        ax.set_xlabel("epoch")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def plot_confusion(cm, out_path: Path):
    # Row-normalise so each row shows where that species' test images went.
    cm_norm = cm / cm.sum(axis=1, keepdims=True).clip(min=1)
    fig, ax = plt.subplots(figsize=(11, 10))
    im = ax.imshow(cm_norm, cmap="Greens", vmin=0, vmax=1)
    ax.set_title("Confusion matrix (row-normalised, 200 species in alphabetical order)")
    ax.set_xlabel("predicted species index")
    ax.set_ylabel("true species index")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="archive")
    ap.add_argument("--model-dir", default=str(ML_DIR / "models"))
    ap.add_argument("--out-dir", default=str(ML_DIR / "evaluation" / "results"))
    ap.add_argument("--target-accuracy", type=float, default=0.90,
                    help="threshold is the lowest confidence giving this accuracy on validation")
    args = ap.parse_args()

    model_dir, out_dir = Path(args.model_dir), Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    model = tf.keras.models.load_model(model_dir / "featherly_bird_model.keras", compile=False)
    class_names = json.loads((model_dir / "class_names.json").read_text(encoding="utf-8"))
    metadata_path = model_dir / "model_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    history = json.loads((model_dir / "training_history.json").read_text(encoding="utf-8"))

    # ---------------- Training curves ----------------
    plot_history(history, out_dir / "training_curves.png")

    # ---------------- Validation: choose the confidence threshold ----------------
    val_fraction = metadata["dataset"]["validation_fraction"]
    names_check, _, (va_p, va_y), _ = list_dataset(Path(args.data_dir) / "Train", val_fraction)
    assert names_check == class_names, "class order changed since training!"
    print(f"Predicting {len(va_p)} validation images...")
    val_probs = model.predict(make_eval_dataset(va_p), verbose=2)
    va_y = np.array(va_y)
    thresholds = [round(t, 2) for t in np.arange(0.0, 0.96, 0.05)]
    val_table = threshold_table(val_probs, va_y, thresholds)
    chosen = next(
        (r for r in val_table if r["accuracy_when_accepted"] and r["accuracy_when_accepted"] >= args.target_accuracy),
        val_table[-1],
    )

    # ---------------- Test set ----------------
    test_paths, test_y = list_test_set(Path(args.data_dir) / "Test", class_names)
    print(f"Predicting {len(test_paths)} test images...")
    probs = model.predict(make_eval_dataset(test_paths), verbose=2)
    pred = probs.argmax(axis=1)
    top3 = np.argsort(probs, axis=1)[:, ::-1][:, :3]
    test_acc = accuracy_score(test_y, pred)
    test_top3 = float(np.mean([y in row for y, row in zip(test_y, top3)]))
    test_table = threshold_table(probs, test_y, thresholds)
    test_at_chosen = next(r for r in test_table if r["threshold"] == chosen["threshold"])

    labels = list(range(len(class_names)))
    readable = [n.replace("_", " ") for n in class_names]
    report_txt = classification_report(test_y, pred, labels=labels, target_names=readable, digits=3, zero_division=0)
    (out_dir / "classification_report.txt").write_text(report_txt, encoding="utf-8")

    p, r, f1, support = precision_recall_fscore_support(test_y, pred, labels=labels, zero_division=0)
    per_species = sorted(
        [
            {"species": readable[i], "precision": round(float(p[i]), 3), "recall": round(float(r[i]), 3),
             "f1": round(float(f1[i]), 3), "test_images": int(support[i])}
            for i in labels
        ],
        key=lambda d: d["f1"],
    )
    with open(out_dir / "per_species_metrics.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_species[0]))
        w.writeheader()
        w.writerows(per_species)

    cm = confusion_matrix(test_y, pred, labels=labels)
    np.savetxt(out_dir / "confusion_matrix.csv", cm, fmt="%d", delimiter=",")
    plot_confusion(cm, out_dir / "confusion_matrix.png")
    off_diag = [(cm[i, j], readable[i], readable[j]) for i in labels for j in labels if i != j and cm[i, j] > 0]
    top_confusions = sorted(off_diag, reverse=True)[:15]

    # ---------------- Print summary ----------------
    m = metadata["metrics"]
    print("\n================ EVALUATION SUMMARY ================")
    print(f"Species                 : {len(class_names)}")
    print(f"Train accuracy          : {m['train_accuracy']:.4f}  (no augmentation)")
    print(f"Validation accuracy     : {m['val_accuracy']:.4f}  (top-3 {m['val_top3_accuracy']:.4f})")
    print(f"TEST accuracy           : {test_acc:.4f}  ({int((pred == test_y).sum())}/{len(test_y)} correct)")
    print(f"TEST top-3 accuracy     : {test_top3:.4f}")
    print(f"Macro F1 (test)         : {float(np.mean(f1)):.4f}")
    print(f"\nConfidence threshold (chosen on validation for >= {args.target_accuracy:.0%} accuracy): "
          f"{chosen['threshold']:.2f}")
    print(f"   validation: accepts {chosen['coverage']:.1%} of images, "
          f"{chosen['accuracy_when_accepted']:.1%} of those correct")
    print(f"   test      : accepts {test_at_chosen['coverage']:.1%} of images, "
          f"{test_at_chosen['accuracy_when_accepted']:.1%} of those correct")
    print("\n10 hardest species (lowest F1):")
    for d in per_species[:10]:
        print(f"   {d['species']:<32} F1 {d['f1']:.3f}  recall {d['recall']:.3f}  ({d['test_images']} imgs)")
    print("\n10 easiest species (highest F1):")
    for d in per_species[-10:][::-1]:
        print(f"   {d['species']:<32} F1 {d['f1']:.3f}")
    print("\nMost frequent confusions (true -> predicted, count):")
    for n, t, pr in top_confusions[:10]:
        print(f"   {t:<30} -> {pr:<30} {n}")
    print(f"\nFiles written to {out_dir}")
    print("====================================================")

    # ---------------- Update metadata ----------------
    metadata["metrics"].update({
        "test_accuracy": float(test_acc),
        "test_top3_accuracy": test_top3,
        "test_macro_f1": float(np.mean(f1)),
        "test_images": len(test_y),
    })
    metadata["confidence_threshold"] = {
        "value": chosen["threshold"],
        "chosen_on": "validation split",
        "rule": f"lowest threshold with >= {args.target_accuracy:.0%} accuracy on accepted validation images",
        "validation": chosen,
        "test": test_at_chosen,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (out_dir / "threshold_tables.json").write_text(
        json.dumps({"validation": val_table, "test": test_table}, indent=2), encoding="utf-8"
    )
    (out_dir / "summary.json").write_text(json.dumps({
        "test_accuracy": float(test_acc), "test_top3_accuracy": test_top3,
        "test_macro_f1": float(np.mean(f1)),
        "hardest_species": per_species[:10], "top_confusions": [
            {"true": t, "predicted": pr, "count": int(n)} for n, t, pr in top_confusions
        ],
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
