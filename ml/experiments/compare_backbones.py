"""
Phase 5b: which pre-trained backbone gives the best bird features?

WHY THIS SCRIPT EXISTS
  Retraining a full model on CPU takes about an hour, so trying many ideas
  that way is slow. This script does a cheaper, fair comparison instead:

    1. Run each candidate backbone ONCE over the train and validation images
       and save the pooled feature vectors ("embeddings") to disk.
    2. Train the SAME small classifier (Dropout + Dense softmax) on top of
       each backbone's features.
    3. Report validation accuracy, top-3 accuracy, speed and model size.

  This is called a "linear probe". It measures how useful each backbone's
  frozen features are for telling 200 species apart. It mirrors stage 1 of
  train_bird_model.py, which is the stage that produced our current model.

RULES
  - Uses only archive/Train, with exactly the same train/validation split
    (seed 42) as train_bird_model.py. archive/Test is never read here, so the
    test set stays unseen until the final evaluation.
  - Features are taken from un-augmented images (augmenting would multiply
    the CPU time). Validation is scored on the original image, and also with
    "test-time augmentation" (TTA: average of original + mirrored predictions).

Run from the project root with the venv's python:
    python ml/experiments/compare_backbones.py                 # all backbones
    python ml/experiments/compare_backbones.py --only convnext_tiny
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import tensorflow as tf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))
from train_bird_model import SEED, list_dataset  # noqa: E402

# name -> (constructor, input size). All of these Keras models take raw
# 0-255 RGB pixels and normalise internally, like our current EfficientNetB0.
BACKBONES = {
    "efficientnet_b0": (tf.keras.applications.EfficientNetB0, 224),  # current model
    "efficientnet_b3": (tf.keras.applications.EfficientNetB3, 300),
    "efficientnetv2_s": (tf.keras.applications.EfficientNetV2S, 300),
    "convnext_tiny": (tf.keras.applications.ConvNeXtTiny, 224),
}

CACHE_DIR = Path("ml/experiments/cache")       # git-ignored, can be deleted
RESULTS_FILE = Path("ml/experiments/backbone_comparison.json")


def load_image(path, size):
    img = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
    img = tf.image.resize(img, (size, size), method="bilinear", antialias=True)
    return tf.cast(img, tf.float32)


def extract(forward, paths, size, with_flip, batch_size=32):
    """Return (features, features_of_flipped_images or None) for image paths."""
    ds = (tf.data.Dataset.from_tensor_slices(paths)
          .map(lambda p: load_image(p, size), num_parallel_calls=tf.data.AUTOTUNE)
          .batch(batch_size).prefetch(tf.data.AUTOTUNE))
    plain, flipped = [], []
    for i, batch in enumerate(ds):
        plain.append(forward(batch).numpy())
        if with_flip:
            flipped.append(forward(tf.image.flip_left_right(batch)).numpy())
        if i % 50 == 0:
            print(f"    batch {i + 1}/{-(-len(paths) // batch_size)}", flush=True)
    return np.concatenate(plain), (np.concatenate(flipped) if with_flip else None)


def get_features(name, tr_p, va_p):
    cache = CACHE_DIR / f"{name}.npz"
    if cache.exists():
        print(f"  using cached features {cache}")
        d = np.load(cache)
        return d, json.loads(str(d["info"]))

    ctor, size = BACKBONES[name]
    model = ctor(include_top=False, weights="imagenet", pooling="avg", input_shape=(size, size, 3))

    # tf.function compiles the forward pass into a graph: much faster on CPU
    # than calling the Keras model eagerly batch by batch.
    forward = tf.function(lambda x: model(x, training=False), reduce_retracing=True)

    t0 = time.time()
    print(f"  extracting train features ({len(tr_p)} images)")
    tr, _ = extract(forward, tr_p, size, with_flip=False)
    print(f"  extracting validation features ({len(va_p)} images)")
    va, va_f = extract(forward, va_p, size, with_flip=True)
    info = {
        "input_size": size,
        "params_millions": round(model.count_params() / 1e6, 1),
        "feature_dim": int(tr.shape[1]),
        # CPU time per image when processed in batches of 32.
        "cpu_ms_per_image": round((time.time() - t0) * 1000 / (len(tr_p) + 2 * len(va_p)), 1),
        "extraction_minutes": round((time.time() - t0) / 60, 1),
    }
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    np.savez(cache, tr=tr, va=va, va_f=va_f, info=json.dumps(info))
    return np.load(cache), info


def train_head(x_tr, y_tr, x_va, y_va, num_classes):
    """The same small classifier as stage 1 of train_bird_model.py."""
    tf.keras.utils.set_random_seed(SEED)
    head = tf.keras.Sequential([
        tf.keras.Input(shape=(x_tr.shape[1],)),
        tf.keras.layers.Dropout(0.3),
        tf.keras.layers.Dense(num_classes, activation="softmax"),
    ])
    head.compile(optimizer=tf.keras.optimizers.Adam(1e-3),
                 loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    head.fit(x_tr, y_tr, validation_data=(x_va, y_va), epochs=100, batch_size=64, verbose=0,
             callbacks=[tf.keras.callbacks.EarlyStopping("val_loss", patience=8,
                                                         restore_best_weights=True)])
    return head


def scores(probs, y):
    top3 = np.argsort(probs, axis=1)[:, -3:]
    return {
        "accuracy": round(float((probs.argmax(1) == y).mean()), 4),
        "top3_accuracy": round(float((top3 == y[:, None]).any(1).mean()), 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="archive")
    ap.add_argument("--only", nargs="*", choices=list(BACKBONES))
    args = ap.parse_args()

    class_names, (tr_p, tr_y), (va_p, va_y), _ = list_dataset(Path(args.data_dir) / "Train", 0.15)
    tr_y, va_y = np.array(tr_y), np.array(va_y)
    print(f"train {len(tr_p)} | validation {len(va_p)} | species {len(class_names)}")

    results = json.loads(RESULTS_FILE.read_text()) if RESULTS_FILE.exists() else {}
    for name in args.only or BACKBONES:
        print(f"\n=== {name} ===")
        d, info = get_features(name, tr_p, va_p)
        head = train_head(d["tr"], tr_y, d["va"], va_y, len(class_names))
        p = head.predict(d["va"], verbose=0)
        p_tta = (p + head.predict(d["va_f"], verbose=0)) / 2
        results[name] = {**info, "val": scores(p, va_y), "val_with_flip_tta": scores(p_tta, va_y)}
        print(json.dumps(results[name], indent=2))
        RESULTS_FILE.write_text(json.dumps(results, indent=2))

    print("\nSummary (validation set, never the test set):")
    print(f"{'backbone':18} {'size':>5} {'params':>7} {'val acc':>8} {'+TTA':>6} {'top-3':>6} {'ms/img':>7}")
    for name, r in results.items():
        print(f"{name:18} {r['input_size']:>5} {r['params_millions']:>6}M "
              f"{r['val']['accuracy']:>8.3f} {r['val_with_flip_tta']['accuracy']:>6.3f} "
              f"{r['val']['top3_accuracy']:>6.3f} {r['cpu_ms_per_image']:>7}")


if __name__ == "__main__":
    main()
