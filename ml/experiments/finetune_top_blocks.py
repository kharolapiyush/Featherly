"""
Experiment: does fine-tuning the top blocks of EfficientNetB3 beat the
frozen-backbone linear probe (76.6% validation accuracy on the original 200)?

WHY THIS WAY
  Fine-tuning the whole network on a CPU is too slow. The lower blocks
  (stem .. block5) learn generic edges and textures, so they stay frozen;
  their output for every training image is computed ONCE and cached
  (19x19x136 per image, float16). Training then runs only block6, block7,
  top_conv and the classifier on those cached activations, which is several
  times cheaper than a full forward/backward pass.

  BatchNorm layers stay frozen (standard practice when fine-tuning with small
  batches). Augmentation: random left-right flip of the cached activation map
  (approximately the same as flipping the photo).

  The head is first trained on pooled features (the linear probe), then the
  top blocks and head are trained together with a small learning rate.

DATA: original 200 species only, the v1 train/val split (seed 42).
      Only validation accuracy is reported. The test set is not touched.

Usage (project root, venv python):
    python ml/experiments/finetune_top_blocks.py [--from block6a|block7a] [--epochs 8]
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import tensorflow as tf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "training"))
from train_bird_model import SEED, list_dataset  # noqa: E402

CACHE = ROOT / "ml" / "experiments" / "cache"
OUT = ROOT / "ml" / "experiments" / "finetune_top_blocks.json"
SIZE = 300
CUT = "block6a_expand_conv"   # activations are cached at this layer's input


def load(path):
    img = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
    img = tf.image.resize(img, (SIZE, SIZE), method="bilinear", antialias=True)
    return tf.cast(img, tf.float32)


def cached_activations(bottom, name, paths):
    key = hashlib.md5(json.dumps(paths).encode()).hexdigest()[:10]
    f = CACHE / f"b3_{CUT}_{name}_{key}.npy"
    if f.exists():
        return np.load(f, mmap_mode="r")
    fwd = tf.function(lambda x: bottom(x, training=False))
    ds = (tf.data.Dataset.from_tensor_slices(paths).map(load, num_parallel_calls=tf.data.AUTOTUNE)
          .batch(32).prefetch(tf.data.AUTOTUNE))
    out = np.lib.format.open_memmap(f.with_suffix(".tmp.npy"), mode="w+", dtype=np.float16,
                                    shape=(len(paths), *bottom.output.shape[1:]))
    i, t0 = 0, time.time()
    for b, x in enumerate(ds):
        a = fwd(x).numpy().astype(np.float16)
        out[i:i + len(a)] = a
        i += len(a)
        if b % 40 == 0:
            print(f"    {name}: {i}/{len(paths)} images, {time.time() - t0:.0f}s", flush=True)
    out.flush()
    del out
    f.with_suffix(".tmp.npy").replace(f)
    return np.load(f, mmap_mode="r")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="block6a",
                    help="first trainable block: block6a (block6+7) or block7a (block7 only)")
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-4)
    args = ap.parse_args()
    tf.keras.utils.set_random_seed(SEED)

    names, (tr_p, tr_y), (va_p, va_y), _ = list_dataset(ROOT / "archive" / "Train", 0.15)
    n = len(names)
    tr_y, va_y = np.asarray(tr_y), np.asarray(va_y)

    base = tf.keras.applications.EfficientNetB3(include_top=False, weights="imagenet", pooling="avg",
                                                input_shape=(SIZE, SIZE, 3))
    cut = base.get_layer(CUT).input
    bottom = tf.keras.Model(base.input, cut)
    top = tf.keras.Model(cut, base.output)

    a_tr = cached_activations(bottom, "cub_train", tr_p)
    a_va = cached_activations(bottom, "cub_val", va_p)
    print(f"activations: train {a_tr.shape}, val {a_va.shape}")

    # Which layers train: everything from the chosen block onwards, except BatchNorm.
    started = False
    for layer in top.layers:
        started = started or layer.name.startswith(args.start)
        layer.trainable = started and not isinstance(layer, tf.keras.layers.BatchNormalization)

    # ---- step 1: linear probe on pooled features (the baseline) ----
    pool = tf.function(lambda x: top(x, training=False))
    def pooled(a):
        return np.concatenate([pool(tf.constant(a[i:i + 64], tf.float32)).numpy() for i in range(0, len(a), 64)])
    f_tr, f_va = pooled(a_tr), pooled(a_va)
    head = tf.keras.Sequential([tf.keras.Input((f_tr.shape[1],)), tf.keras.layers.Dropout(0.3),
                                tf.keras.layers.Dense(n, activation="softmax")])
    head.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy",
                 metrics=["accuracy"])
    head.fit(f_tr, tr_y, validation_data=(f_va, va_y), epochs=100, batch_size=64, verbose=0,
             callbacks=[tf.keras.callbacks.EarlyStopping("val_loss", patience=8, restore_best_weights=True)])
    probe_acc = head.evaluate(f_va, va_y, verbose=0)[1]
    print(f"linear probe validation accuracy: {probe_acc:.4f}")

    # ---- step 2: fine-tune top blocks + head together ----
    inp = tf.keras.Input(a_tr.shape[1:])
    x = top(inp)
    x = tf.keras.layers.Dropout(0.3)(x)
    out = tf.keras.layers.Dense(n, activation="softmax", name="species")(x)
    model = tf.keras.Model(inp, out)
    model.get_layer("species").set_weights(head.layers[-1].get_weights())
    print(f"trainable parameters: {sum(int(np.prod(w.shape)) for w in model.trainable_weights):,}")

    def gen(a, y, shuffle):
        idx = np.random.permutation(len(a)) if shuffle else np.arange(len(a))
        for i in idx:
            yield a[i], y[i]
    spec = (tf.TensorSpec(a_tr.shape[1:], tf.float16), tf.TensorSpec((), tf.int64))
    flip = lambda a, y: (tf.cond(tf.random.uniform(()) < 0.5, lambda: tf.reverse(a, [1]), lambda: a), y)
    tr_ds = (tf.data.Dataset.from_generator(lambda: gen(a_tr, tr_y, True), output_signature=spec)
             .map(flip).map(lambda a, y: (tf.cast(a, tf.float32), y)).batch(32).prefetch(4))
    va_ds = (tf.data.Dataset.from_generator(lambda: gen(a_va, va_y, False), output_signature=spec)
             .map(lambda a, y: (tf.cast(a, tf.float32), y)).batch(64).prefetch(4))

    steps = args.epochs * int(np.ceil(len(a_tr) / 32))
    sched = tf.keras.optimizers.schedules.CosineDecay(args.lr, steps, warmup_target=None)
    model.compile(optimizer=tf.keras.optimizers.AdamW(sched, weight_decay=1e-4),
                  loss=tf.keras.losses.SparseCategoricalCrossentropy(),
                  metrics=["accuracy"])
    t0 = time.time()
    hist = model.fit(tr_ds, validation_data=va_ds, epochs=args.epochs, verbose=2)
    best = int(np.argmax(hist.history["val_accuracy"]))
    result = {
        "trainable_from": args.start, "epochs": args.epochs, "lr": args.lr,
        "linear_probe_val_accuracy": round(float(probe_acc), 4),
        "finetuned_val_accuracy_per_epoch": [round(v, 4) for v in hist.history["val_accuracy"]],
        "best_epoch": best + 1,
        "best_val_accuracy": round(hist.history["val_accuracy"][best], 4),
        "train_minutes": round((time.time() - t0) / 60, 1),
    }
    print(json.dumps(result, indent=2))
    allr = json.loads(OUT.read_text()) if OUT.exists() else []
    OUT.write_text(json.dumps(allr + [result], indent=2) + "\n")


if __name__ == "__main__":
    main()
