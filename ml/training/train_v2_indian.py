"""
Phase 9: train model v2 = the original 200 species + common Indian birds,
on a stronger backbone (EfficientNetB3 at 300 px).

WHY THIS DESIGN
  - ml/experiments/compare_backbones.py showed EfficientNetB3 features give
    76.6% validation accuracy on the original species vs 72.3% for B0.
  - ml/experiments/finetune_top_blocks.py showed that also fine-tuning the
    top of the network (block6, block7, top_conv) raises that to 79.6%
    (validation, original 200), so v2 is trained in two steps:
      1. the classifier head on frozen features, then
      2. block6 + block7 + top_conv + head together, small learning rate.
  - To make step 2 affordable on a CPU, the frozen lower part of the network
    (stem .. block5) runs ONCE per image and its output is cached as float16
    in ml/experiments/cache. BatchNorm stays frozen; augmentation is a random
    left-right flip of the cached activation map.

DATA AND SPLITS (no test leakage)
  Original 200:  archive/Train split 85/15 into train/val exactly as in v1
                 (seed 42); archive/Test is the test set.
  Indian birds:  datasets/indian_birds, split 70/15/15 BY OBSERVER in
                 ml/data/indian_birds_manifest.csv; photos listed in
                 ml/data/indian_birds_excluded.json are skipped.
  Class order:   the original 200 keep their index (so species ids and
                 species/birds.json stay valid); new species are appended.
  Model selection and the confidence threshold use validation data only.
  The test sets are scored once, at the end.

OUTPUT: ml/models/v2/  (model .keras is git-ignored; json files are kept)

Run from the project root with the venv's python:
    python ml/training/train_v2_indian.py
"""

import csv
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import tensorflow as tf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_bird_model import SEED, list_dataset  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "archive"
INDIAN = ROOT / "datasets" / "indian_birds"
MANIFEST = ROOT / "ml" / "data" / "indian_birds_manifest.csv"
EXCLUDED = ROOT / "ml" / "data" / "indian_birds_excluded.json"
V1_CLASSES = ROOT / "ml" / "models" / "class_names.json"
CACHE = ROOT / "ml" / "experiments" / "cache"
OUT = ROOT / "ml" / "models" / "v2"

SIZE = 300
BACKBONE = tf.keras.applications.EfficientNetB3
CUT = "block6a_expand_conv"     # activations cached at this layer's input (end of block5)
FINETUNE_FROM = "block6a"       # first fine-tuned block
FINETUNE_EPOCHS = 8             # chosen in ml/experiments/finetune_top_blocks.py (validation only)
FINETUNE_LR = 1e-4
TARGET_ACCURACY = 0.90   # threshold rule, same as v1: lowest threshold whose accepted
                         # validation predictions are at least 90% correct


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def collect():
    v1 = json.loads(V1_CLASSES.read_text(encoding="utf-8"))
    names, (tr_p, tr_y), (va_p, va_y), _ = list_dataset(ARCHIVE / "Train", 0.15)
    assert names == v1, "archive/Train classes no longer match ml/models/class_names.json"
    index = {n: i for i, n in enumerate(v1)}
    te_p, te_y = [], []
    for n in v1:
        for f in sorted((ARCHIVE / "Test" / n).glob("*.jpg")):
            te_p.append(str(f)); te_y.append(index[n])

    excluded = json.loads(EXCLUDED.read_text(encoding="utf-8")) if EXCLUDED.exists() else {}
    rows = [r for r in csv.DictReader(MANIFEST.open(encoding="utf-8")) if r["photo_id"] not in excluded]
    new_classes = sorted({r["class_name"] for r in rows if r["class_name"] not in index})
    class_names = v1 + new_classes
    index = {n: i for i, n in enumerate(class_names)}
    india = {s: ([], []) for s in ("train", "val", "test")}
    for r in rows:
        india[r["split"]][0].append(str(INDIAN / r["class_name"] / f"{r['photo_id']}.jpg"))
        india[r["split"]][1].append(index[r["class_name"]])
    return class_names, len(v1), {
        "cub_train": (tr_p, tr_y), "cub_val": (va_p, va_y), "cub_test": (te_p, te_y),
        "india_train": india["train"], "india_val": india["val"], "india_test": india["test"],
    }, len(excluded)


def load(path):
    img = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
    img = tf.image.resize(img, (SIZE, SIZE), method="bilinear", antialias=True)
    return tf.cast(img, tf.float32)


def activations(bottom, name, paths):
    """block5 outputs (float16) for a list of images, cached on disk by path list."""
    key = hashlib.md5(json.dumps(paths).encode()).hexdigest()[:10]
    f = CACHE / f"b3_{CUT}_{name}_{key}.npy"
    if f.exists():
        return np.load(f, mmap_mode="r")
    print(f"  computing block5 outputs for {name}: {len(paths)} images", flush=True)
    fwd = tf.function(lambda x: bottom(x, training=False))
    ds = (tf.data.Dataset.from_tensor_slices(paths).map(load, num_parallel_calls=tf.data.AUTOTUNE)
          .batch(32).prefetch(tf.data.AUTOTUNE))
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp.npy")
    out = np.lib.format.open_memmap(tmp, mode="w+", dtype=np.float16, shape=(len(paths), *bottom.output.shape[1:]))
    i, t0 = 0, time.time()
    for b, x in enumerate(ds):
        a = fwd(x).numpy().astype(np.float16)
        out[i:i + len(a)] = a
        i += len(a)
        if b % 50 == 0:
            print(f"    {i}/{len(paths)} images, {time.time() - t0:.0f}s", flush=True)
    out.flush()
    del out
    tmp.replace(f)
    return np.load(f, mmap_mode="r")


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def metrics(probs, y, num_classes):
    y = np.asarray(y)
    pred = probs.argmax(1)
    top3 = np.argsort(probs, axis=1)[:, -3:]
    f1s = []
    for c in np.unique(y):
        tp = np.sum((pred == c) & (y == c)); fp = np.sum((pred == c) & (y != c)); fn = np.sum((pred != c) & (y == c))
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return {"images": int(len(y)), "accuracy": round(float((pred == y).mean()), 4),
            "top3_accuracy": round(float((top3 == y[:, None]).any(1).mean()), 4),
            "macro_f1": round(float(np.mean(f1s)), 4)}


def choose_threshold(probs, y):
    conf, correct = probs.max(1), probs.argmax(1) == np.asarray(y)
    for t in np.round(np.arange(0.30, 0.96, 0.01), 2):
        keep = conf >= t
        if keep.sum() and correct[keep].mean() >= TARGET_ACCURACY:
            return float(t), float(keep.mean()), float(correct[keep].mean())
    return 0.95, float((conf >= 0.95).mean()), float(correct[conf >= 0.95].mean())


def at_threshold(probs, y, t):
    conf, correct = probs.max(1), probs.argmax(1) == np.asarray(y)
    keep = conf >= t
    return {"accepted_fraction": round(float(keep.mean()), 4),
            "accuracy_on_accepted": round(float(correct[keep].mean()), 4) if keep.any() else None}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    tf.keras.utils.set_random_seed(SEED)
    t_start = time.time()
    class_names, n_v1, data, n_excluded = collect()
    global OUT, FINETUNE_EPOCHS
    if os.environ.get("V2_SMOKE_TEST"):      # quick end-to-end check of the script on a few images
        data = {k: (p[::max(1, len(p) // 64)][:64], y[::max(1, len(p) // 64)][:64]) for k, (p, y) in data.items()}
        OUT, FINETUNE_EPOCHS = Path(os.environ["V2_SMOKE_TEST"]), 1
    n = len(class_names)
    for k, (p, _) in data.items():
        print(f"  {k:12} {len(p):>5} images")
    print(f"classes: {n} ({n_v1} original + {n - n_v1} Indian), excluded photos: {n_excluded}")

    base = BACKBONE(include_top=False, weights="imagenet", pooling="avg", input_shape=(SIZE, SIZE, 3))
    cut = base.get_layer(CUT).input
    bottom = tf.keras.Model(base.input, cut)     # frozen: stem .. block5
    top = tf.keras.Model(cut, base.output)       # fine-tuned: block6, block7, top_conv (shares base's layers)

    A = {k: activations(bottom, k, p) for k, (p, _) in data.items()}
    Y = {k: np.asarray(y) for k, (_, y) in data.items()}
    tr_keys, va_keys = ("cub_train", "india_train"), ("cub_val", "india_val")
    y_tr = np.concatenate([Y[k] for k in tr_keys])
    y_va = np.concatenate([Y[k] for k in va_keys])

    # ---- step 1: the classifier head on pooled (frozen) features ----
    print("\nstep 1: training the classifier head on frozen features")
    pool = tf.function(lambda x: top(x, training=False))
    def pooled(a):
        return np.concatenate([pool(tf.constant(a[i:i + 64], tf.float32)).numpy() for i in range(0, len(a), 64)])
    f_tr = np.concatenate([pooled(A[k]) for k in tr_keys])
    f_va = np.concatenate([pooled(A[k]) for k in va_keys])
    head = tf.keras.Sequential([
        tf.keras.Input(shape=(f_tr.shape[1],)),
        tf.keras.layers.Dropout(0.3, name="dropout"),
        tf.keras.layers.Dense(n, activation="softmax", name="species"),
    ])
    head.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy",
                 metrics=["accuracy"])
    hist = head.fit(f_tr, y_tr, validation_data=(f_va, y_va), epochs=100, batch_size=64, verbose=2,
                    callbacks=[tf.keras.callbacks.EarlyStopping("val_loss", patience=8, restore_best_weights=True)])
    probe_val = {"original_200": round(float(head.evaluate(pooled(A["cub_val"]), Y["cub_val"], verbose=0)[1]), 4),
                 "indian": round(float(head.evaluate(pooled(A["india_val"]), Y["india_val"], verbose=0)[1]), 4)}
    print(f"frozen-backbone validation accuracy: {probe_val}")

    # ---- step 2: fine-tune block6, block7, top_conv and the head together ----
    started = False
    for layer in top.layers:
        started = started or layer.name.startswith(FINETUNE_FROM)
        layer.trainable = started and not isinstance(layer, tf.keras.layers.BatchNormalization)
    inp = tf.keras.Input(A["cub_train"].shape[1:])
    x = tf.keras.layers.Dropout(0.3, name="dropout")(top(inp))
    ft = tf.keras.Model(inp, tf.keras.layers.Dense(n, activation="softmax", name="species")(x))
    ft.get_layer("species").set_weights(head.get_layer("species").get_weights())
    print(f"\nstep 2: fine-tuning, {sum(int(np.prod(w.shape)) for w in ft.trainable_weights):,} trainable parameters")

    tr_src = [(A[k], Y[k]) for k in tr_keys]
    index = [(s, i) for s, (a, _) in enumerate(tr_src) for i in range(len(a))]
    shape = A["cub_train"].shape[1:]
    def gen():
        for j in np.random.permutation(len(index)):
            s, i = index[j]
            yield tr_src[s][0][i], tr_src[s][1][i]
    spec = (tf.TensorSpec(shape, tf.float16), tf.TensorSpec((), tf.int64))
    flip = lambda a, y: (tf.cond(tf.random.uniform(()) < 0.5, lambda: tf.reverse(a, [1]), lambda: a), y)
    tr_ds = (tf.data.Dataset.from_generator(gen, output_signature=spec)
             .map(flip).map(lambda a, y: (tf.cast(a, tf.float32), y)).batch(32).prefetch(4))
    steps = FINETUNE_EPOCHS * int(np.ceil(len(index) / 32))
    ft.compile(optimizer=tf.keras.optimizers.AdamW(tf.keras.optimizers.schedules.CosineDecay(FINETUNE_LR, steps),
                                                   weight_decay=1e-4),
               loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    ft_hist = ft.fit(tr_ds, epochs=FINETUNE_EPOCHS, verbose=2)

    run = tf.function(lambda x: ft(x, training=False))
    def predict(a):
        return np.concatenate([run(tf.constant(a[i:i + 64], tf.float32)).numpy() for i in range(0, len(a), 64)])
    p = {k: predict(A[k]) for k in A}

    # ---- full model: raw 300x300 image in, probabilities out ----
    # `top` shares its layers with `base`, so base now holds the fine-tuned weights.
    for layer in base.layers:
        layer.trainable = False
    inputs = tf.keras.Input(shape=(SIZE, SIZE, 3), name="image")
    x = base(inputs, training=False)
    x = tf.keras.layers.Dropout(0.3, name="dropout")(x)
    outputs = tf.keras.layers.Dense(n, activation="softmax", name="species")(x)
    model = tf.keras.Model(inputs, outputs, name="featherly_v2_efficientnetb3")
    model.get_layer("species").set_weights(ft.get_layer("species").get_weights())

    # Sanity check: the assembled model must match the fine-tuned model on cached
    # activations (small differences come from storing activations as float16).
    sample = np.stack([load(q).numpy() for q in data["india_val"][0][:16]])
    full = model.predict(sample, verbose=0)
    diff = np.abs(full - p["india_val"][:16]).max()
    same = float((full.argmax(1) == p["india_val"][:16].argmax(1)).mean())
    print(f"assembled model vs fine-tuned model: max difference {diff:.2e}, same top-1 {same:.0%}")
    assert diff < 5e-2 and same >= 0.9, "assembled model does not reproduce the fine-tuned model"

    # ---- threshold from validation, then the one-time test evaluation ----
    p_va = np.concatenate([p[k] for k in va_keys])
    thr, acc_frac, acc_acc = choose_threshold(p_va, y_va)
    results = {
        "validation": {
            "original_200": metrics(p["cub_val"], Y["cub_val"], n),
            "indian": metrics(p["india_val"], Y["india_val"], n),
            "all": metrics(p_va, y_va, n),
        },
        "test": {
            "original_200": {**metrics(p["cub_test"], Y["cub_test"], n),
                             **at_threshold(p["cub_test"], Y["cub_test"], thr)},
            "indian": {**metrics(p["india_test"], Y["india_test"], n),
                       **at_threshold(p["india_test"], Y["india_test"], thr)},
        },
        "validation_frozen_backbone_only": probe_val,
        "train_accuracy_last_epoch": round(float(ft_hist.history["accuracy"][-1]), 4),
    }
    y_te = np.concatenate([Y["cub_test"], Y["india_test"]])
    p_te = np.concatenate([p["cub_test"], p["india_test"]])
    results["test"]["all"] = {**metrics(p_te, y_te, n), **at_threshold(p_te, y_te, thr)}

    # Per-class test scores for the Indian species (for the README / failure analysis).
    per_class = []
    y_in, pred_in = Y["india_test"], p["india_test"].argmax(1)
    for c in sorted(set(y_in.tolist())):
        m = y_in == c
        per_class.append({"class_name": class_names[c], "test_images": int(m.sum()),
                          "accuracy": round(float((pred_in[m] == c).mean()), 3),
                          "most_confused_with": class_names[int(np.bincount(pred_in[m][pred_in[m] != c]).argmax())]
                          if (pred_in[m] != c).any() else None})

    # ---- save ----
    OUT.mkdir(parents=True, exist_ok=True)
    model.save(OUT / "featherly_bird_model.keras")
    (OUT / "class_names.json").write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    (OUT / "indian_per_class_test.json").write_text(json.dumps(per_class, indent=1), encoding="utf-8")
    meta = {
        "model_name": "featherly_v2_efficientnetb3",
        "model_version": datetime.now(timezone.utc).strftime("v2-efficientnetb3-%Y%m%d"),
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "architecture": "EfficientNetB3 (ImageNet weights; block6, block7 and top_conv fine-tuned) "
                        "+ GlobalAveragePooling + Dropout(0.3) + Dense softmax",
        "framework": f"TensorFlow {tf.__version__}",
        "input": {"size": [SIZE, SIZE], "channels": 3, "color": "RGB",
                  "pixel_range": "0-255 float32 (no /255; EfficientNet rescales internally)",
                  "resize": "bilinear with antialias, aspect ratio not preserved"},
        "num_classes": n, "num_original_classes": n_v1, "num_indian_classes": n - n_v1,
        "class_names_file": "class_names.json",
        "data": {k: len(v[0]) for k, v in data.items()} | {"indian_photos_excluded": n_excluded},
        "training": {"method": "1) head trained on frozen features; 2) block6, block7, top_conv and head "
                               "fine-tuned together on cached block5 outputs (BatchNorm frozen, random flips)",
                     "head_epochs": len(hist.history["loss"]), "finetune_epochs": FINETUNE_EPOCHS,
                     "finetune_learning_rate": f"{FINETUNE_LR} cosine decay, AdamW weight decay 1e-4",
                     "batch_size": 32, "device": "CPU", "total_seconds": round(time.time() - t_start)},
        "confidence_threshold": {"value": thr, "rule": f"lowest threshold with >= {TARGET_ACCURACY:.0%} accuracy "
                                 "on accepted validation images", "validation_accepted_fraction": round(acc_frac, 4),
                                 "validation_accuracy_on_accepted": round(acc_acc, 4)},
        "metrics": results,
    }
    (OUT / "model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    print(f"threshold {thr:.2f}; saved to {OUT}; total {(time.time() - t_start) / 60:.1f} min")


if __name__ == "__main__":
    main()
