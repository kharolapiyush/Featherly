"""
Phase 4 / 5: Train the Featherly bird classifier with transfer learning.

WHAT THIS DOES
  1. Reads archive/Train (the Test folder is NOT touched here).
  2. Splits Train into train (85%) and validation (15%), per species.
  3. Builds EfficientNetB0 (pre-trained on ImageNet) + a new classifier head.
  4. Stage 1: freezes the pre-trained base and trains only the new head.
  5. Stage 2: unfreezes the top of the base and fine-tunes with a small
     learning rate.
  6. Saves the model, class names, history and metadata to ml/models/.

Run from the project root (with the venv's python):
    python ml/training/train_bird_model.py            # full training
    python ml/training/train_bird_model.py --smoke    # 2-minute speed test
"""

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import tensorflow as tf

# Make `featherly_ml` importable when running this file directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from featherly_ml.preprocessing import IMAGE_SIZE, decode_and_resize  # noqa: E402

SEED = 42
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

# Exact duplicate of a Test image found by ml/data/inspect_dataset.py.
# Excluded from training so the test set stays truly unseen.
EXCLUDED_TRAIN_FILES = {"Pigeon_Guillemot/Pigeon_Guillemot_0081_40339.jpg"}


# ---------------------------------------------------------------------------
# 1. Find the images and build a stratified train / validation split
# ---------------------------------------------------------------------------
def list_dataset(train_dir: Path, val_fraction: float):
    """Return class_names, (train_paths, train_labels), (val_paths, val_labels).

    class_names is sorted alphabetically. Label i ALWAYS means class_names[i],
    and this exact list is saved to class_names.json.
    """
    class_names = sorted(p.name for p in train_dir.iterdir() if p.is_dir())
    rng = random.Random(SEED)
    train, val = ([], []), ([], [])
    excluded = 0

    for label, name in enumerate(class_names):
        files = sorted(
            f for f in (train_dir / name).iterdir()
            if f.suffix.lower() in IMAGE_EXTENSIONS
        )
        kept = [f for f in files if f"{name}/{f.name}" not in EXCLUDED_TRAIN_FILES]
        excluded += len(files) - len(kept)
        rng.shuffle(kept)
        # "Stratified": every species gives the same fraction to validation.
        n_val = max(1, round(len(kept) * val_fraction))
        for f in kept[:n_val]:
            val[0].append(str(f)); val[1].append(label)
        for f in kept[n_val:]:
            train[0].append(str(f)); train[1].append(label)

    return class_names, train, val, excluded


# ---------------------------------------------------------------------------
# 2. tf.data pipelines
# ---------------------------------------------------------------------------
# Augmentation = random, realistic changes to training images so the model
# learns "bird features", not exact pixels. Only applied to training data.
augment = tf.keras.Sequential(
    [
        tf.keras.layers.RandomFlip("horizontal"),       # birds face both ways
        tf.keras.layers.RandomRotation(0.05),           # about +/- 18 degrees
        tf.keras.layers.RandomZoom((-0.15, 0.15)),
        tf.keras.layers.RandomTranslation(0.1, 0.1),
        tf.keras.layers.RandomContrast(0.15),
        tf.keras.layers.RandomBrightness(0.15, value_range=(0, 255)),
    ],
    name="augmentation",
)


def make_dataset(paths, labels, batch_size, training: bool):
    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    if training:
        ds = ds.shuffle(len(paths), seed=SEED, reshuffle_each_iteration=True)
    ds = ds.map(
        lambda p, y: (decode_and_resize(tf.io.read_file(p)), y),
        num_parallel_calls=tf.data.AUTOTUNE,
    )
    ds = ds.batch(batch_size)
    if training:
        ds = ds.map(lambda x, y: (augment(x, training=True), y), num_parallel_calls=tf.data.AUTOTUNE)
    return ds.prefetch(tf.data.AUTOTUNE)


# ---------------------------------------------------------------------------
# 3. The model
# ---------------------------------------------------------------------------
def build_model(num_classes: int):
    base = tf.keras.applications.EfficientNetB0(
        include_top=False,          # drop ImageNet's 1000-class layer
        weights="imagenet",         # start from pre-trained knowledge
        input_shape=(*IMAGE_SIZE, 3),
    )
    base.trainable = False          # stage 1: freeze

    inputs = tf.keras.Input(shape=(*IMAGE_SIZE, 3), name="image")  # raw 0-255 pixels
    # training=False keeps BatchNorm layers in inference mode, even later
    # when we unfreeze; this is the recommended way to fine-tune.
    x = base(inputs, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="avg_pool")(x)
    x = tf.keras.layers.Dropout(0.3, name="dropout")(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax", name="species")(x)
    return tf.keras.Model(inputs, outputs, name="featherly_efficientnetb0"), base


def compile_model(model, learning_rate):
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate),
        loss="sparse_categorical_crossentropy",  # labels are integers 0..N-1
        metrics=[
            "accuracy",
            tf.keras.metrics.SparseTopKCategoricalAccuracy(k=3, name="top3_accuracy"),
        ],
    )


def callbacks(checkpoint_path: Path, patience: int):
    return [
        # Stop when validation loss stops improving; roll back to the best epoch.
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=patience, restore_best_weights=True, verbose=1
        ),
        # Save the best model so far, in case training is interrupted.
        tf.keras.callbacks.ModelCheckpoint(
            str(checkpoint_path), monitor="val_loss", save_best_only=True, verbose=1
        ),
        # Halve the learning rate if validation loss plateaus.
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=max(1, patience - 1), min_lr=1e-6, verbose=1
        ),
        tf.keras.callbacks.CSVLogger(str(checkpoint_path.with_suffix(".log.csv")), append=True),
    ]


# ---------------------------------------------------------------------------
# 4. Main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="archive")
    ap.add_argument("--out-dir", default="ml/models")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--val-fraction", type=float, default=0.15)
    ap.add_argument("--head-epochs", type=int, default=15)
    ap.add_argument("--finetune-epochs", type=int, default=10)
    ap.add_argument("--finetune-layers", type=int, default=60,
                    help="how many layers at the top of EfficientNetB0 to unfreeze")
    ap.add_argument("--head-lr", type=float, default=1e-3)
    ap.add_argument("--finetune-lr", type=float, default=1e-4)
    ap.add_argument("--smoke", action="store_true", help="tiny run to measure speed")
    args = ap.parse_args()

    tf.keras.utils.set_random_seed(SEED)
    out_dir = Path(args.out_dir)
    ckpt_dir = out_dir / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    class_names, (tr_p, tr_y), (va_p, va_y), excluded = list_dataset(
        Path(args.data_dir) / "Train", args.val_fraction
    )
    print(f"Species: {len(class_names)} | train images: {len(tr_p)} | "
          f"validation images: {len(va_p)} | excluded duplicates: {excluded}")
    print("GPUs:", tf.config.list_physical_devices("GPU") or "none (training on CPU)")

    if args.smoke:
        # Use a small subset just to measure seconds per batch.
        tr_p, tr_y = tr_p[: args.batch_size * 10], tr_y[: args.batch_size * 10]
        va_p, va_y = va_p[: args.batch_size * 3], va_y[: args.batch_size * 3]
        args.head_epochs, args.finetune_epochs = 1, 1

    train_ds = make_dataset(tr_p, tr_y, args.batch_size, training=True)
    val_ds = make_dataset(va_p, va_y, args.batch_size, training=False)

    model, base = build_model(len(class_names))
    history = defaultdict(list)
    stage_of_epoch = []
    t0 = time.time()

    # ---- Stage 1: train the new head only ----
    print("\n=== Stage 1: training classifier head (base frozen) ===")
    compile_model(model, args.head_lr)
    model.summary(show_trainable=False, expand_nested=False)
    h1 = model.fit(train_ds, validation_data=val_ds, epochs=args.head_epochs,
                   callbacks=callbacks(ckpt_dir / "stage1_best.keras", patience=3), verbose=2)
    for k, v in h1.history.items():
        history[k].extend(float(x) for x in v)
    stage_of_epoch += ["head"] * len(h1.history["loss"])
    t_stage1 = time.time() - t0

    # ---- Stage 2: fine-tune the top of the base ----
    if args.finetune_epochs > 0 and args.finetune_layers > 0:
        print(f"\n=== Stage 2: fine-tuning top {args.finetune_layers} layers ===")
        base.trainable = True
        for layer in base.layers[: -args.finetune_layers]:
            layer.trainable = False
        # BatchNorm layers stay frozen: their statistics come from ImageNet and
        # updating them with small batches tends to hurt.
        for layer in base.layers:
            if isinstance(layer, tf.keras.layers.BatchNormalization):
                layer.trainable = False
        compile_model(model, args.finetune_lr)  # recompile after changing trainable
        h2 = model.fit(train_ds, validation_data=val_ds, epochs=args.finetune_epochs,
                       callbacks=callbacks(ckpt_dir / "stage2_best.keras", patience=3), verbose=2)
        for k, v in h2.history.items():
            if k == "learning_rate":
                continue
            history[k].extend(float(x) for x in v)
        stage_of_epoch += ["finetune"] * len(h2.history["loss"])

    train_seconds = time.time() - t0

    # Final metrics of the restored-best model on train (no augmentation) and val.
    print("\n=== Final evaluation on train (no augmentation) and validation ===")
    train_eval_ds = make_dataset(tr_p, tr_y, args.batch_size, training=False)
    train_metrics = model.evaluate(train_eval_ds, return_dict=True, verbose=2)
    val_metrics = model.evaluate(val_ds, return_dict=True, verbose=2)

    if args.smoke:
        print(f"\nSMOKE TEST done in {train_seconds:.0f}s (stage 1: {t_stage1:.0f}s). "
              "Nothing saved to ml/models/.")
        return

    # ---- Save everything ----
    model_path = out_dir / "featherly_bird_model.keras"
    model.save(model_path)
    (out_dir / "class_names.json").write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    hist = {k: v for k, v in history.items() if k != "learning_rate"}
    hist["stage"] = stage_of_epoch
    (out_dir / "training_history.json").write_text(json.dumps(hist, indent=2), encoding="utf-8")

    metadata = {
        "model_name": "featherly_efficientnetb0",
        "model_version": datetime.now(timezone.utc).strftime("efficientnetb0-%Y%m%d"),
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "architecture": "EfficientNetB0 (ImageNet weights) + GlobalAveragePooling + Dropout(0.3) + Dense softmax",
        "framework": f"TensorFlow {tf.__version__}",
        "input": {
            "size": list(IMAGE_SIZE), "channels": 3, "color": "RGB",
            "pixel_range": "0-255 float32 (no /255; EfficientNet rescales internally)",
            "resize": "bilinear with antialias, aspect ratio not preserved",
            "preprocessing_function": "ml/featherly_ml/preprocessing.py:decode_and_resize",
        },
        "num_classes": len(class_names),
        "class_names_file": "class_names.json",
        "dataset": {
            "path": args.data_dir,
            "train_images_used": len(tr_p),
            "validation_images": len(va_p),
            "validation_fraction": args.val_fraction,
            "excluded_train_files": sorted(EXCLUDED_TRAIN_FILES),
            "split_seed": SEED,
        },
        "training": {
            "batch_size": args.batch_size,
            "head_epochs_run": stage_of_epoch.count("head"),
            "finetune_epochs_run": stage_of_epoch.count("finetune"),
            "finetune_layers": args.finetune_layers,
            "head_lr": args.head_lr,
            "finetune_lr": args.finetune_lr,
            "device": "GPU" if tf.config.list_physical_devices("GPU") else "CPU",
            "training_seconds": round(train_seconds),
        },
        "metrics": {
            "train_accuracy": train_metrics["accuracy"],
            "train_loss": train_metrics["loss"],
            "val_accuracy": val_metrics["accuracy"],
            "val_top3_accuracy": val_metrics["top3_accuracy"],
            "val_loss": val_metrics["loss"],
            # test metrics are added by ml/evaluation/evaluate_model.py
        },
    }
    (out_dir / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"\nTraining time: {train_seconds/60:.1f} min")
    print(f"Train accuracy: {train_metrics['accuracy']:.4f} | Val accuracy: {val_metrics['accuracy']:.4f} "
          f"| Val top-3: {val_metrics['top3_accuracy']:.4f}")
    print(f"Saved model to {model_path}")


if __name__ == "__main__":
    main()
