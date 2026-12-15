"""
Export the trained Keras model to ONNX so it can run in a web browser
(onnxruntime-web) for the GitHub Pages demo (index.html at the repository root).

Why ONNX: GitHub Pages only serves static files; it cannot run Python.
ONNX Runtime Web runs the same network in the browser with WebAssembly.

Known issue handled here: with Keras 3, tf2onnx turns the two constants of
EfficientNet's built-in Normalization layer (ImageNet mean and variance)
into extra graph INPUTS instead of baking them in. We replace those inputs
with constants holding the layer's real values.

Run from the project root (venv active):
    python ml/export/export_onnx.py --model-dir ml/models/v2
Then check it with:
    python ml/export/export_onnx.py --model-dir ml/models/v2 --verify
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ML_DIR = Path(__file__).resolve().parents[1]
ROOT = ML_DIR.parent
sys.path.insert(0, str(ML_DIR))


def export(model_path: Path, out_path: Path):
    import onnx
    import tensorflow as tf
    import tf2onnx
    from onnx import numpy_helper

    model = tf.keras.models.load_model(model_path, compile=False)
    h, w = model.input_shape[1:3]          # 224 for v1 (B0), 300 for v2 (B3)

    @tf.function(input_signature=[tf.TensorSpec((None, h, w, 3), tf.float32, name="image")])
    def serve(image):
        return {"probabilities": model(image, training=False)}

    proto, _ = tf2onnx.convert.from_function(serve, input_signature=serve.input_signature, opset=17)

    # Real values of the Normalization layer inside the EfficientNet backbone.
    backbone = next(l for l in model.layers if l.name.startswith("efficientnet"))
    norm = backbone.get_layer("normalization")
    mean = np.asarray(norm.mean, dtype=np.float32).reshape(1, 1, 1, 3)
    variance = np.asarray(norm.variance, dtype=np.float32).reshape(1, 1, 1, 3)
    print("normalization mean:", mean.ravel(), "variance:", variance.ravel())

    fixed = []
    for graph_input in list(proto.graph.input):
        name = graph_input.name
        if name == "image":
            continue
        if "normalization/Sub/y" in name:
            value = mean
        elif "normalization/Sqrt/x" in name:
            value = variance
        else:
            raise SystemExit(f"Unexpected extra ONNX input: {name}")
        proto.graph.initializer.append(numpy_helper.from_array(value, name=name))
        proto.graph.input.remove(graph_input)
        fixed.append(name)
    print("baked in as constants:", fixed or "nothing needed")

    onnx.checker.check_model(proto)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(proto, out_path)
    print(f"saved {out_path} ({out_path.stat().st_size / 1e6:.1f} MB)")


def verify(model_path: Path, onnx_path: Path, data_dir: Path, model_dir: Path):
    """Compare ONNX and Keras predictions on every test image."""
    import onnxruntime as ort
    import tensorflow as tf
    from featherly_ml.preprocessing import decode_and_resize

    names = json.loads((model_dir / "class_names.json").read_text(encoding="utf-8"))
    index = {n: i for i, n in enumerate(names)}
    paths, labels = [], []
    for d in sorted((data_dir / "Test").iterdir()):
        for f in sorted(d.glob("*.jpg")):
            paths.append(str(f))
            labels.append(index[d.name])
    labels = np.array(labels)

    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    keras_model = tf.keras.models.load_model(model_path, compile=False)
    size = tuple(keras_model.input_shape[1:3])
    ds = (tf.data.Dataset.from_tensor_slices(paths)
          .map(lambda p: decode_and_resize(tf.io.read_file(p), size), num_parallel_calls=tf.data.AUTOTUNE)
          .batch(64))
    kp, op = [], []
    for batch in ds:
        b = batch.numpy()
        kp.append(keras_model.predict(b, verbose=0))
        op.append(sess.run(["probabilities"], {"image": b})[0])
    kp, op = np.concatenate(kp), np.concatenate(op)
    print(f"Keras test accuracy : {(kp.argmax(1) == labels).mean():.4f}")
    print(f"ONNX  test accuracy : {(op.argmax(1) == labels).mean():.4f}")
    print(f"same top-1 on {(kp.argmax(1) == op.argmax(1)).mean():.2%} of {len(labels)} images")
    print(f"max probability difference: {np.abs(kp - op).max():.2e}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", default=str(ML_DIR / "models"),
                    help="folder with featherly_bird_model.keras, class_names.json, model_metadata.json")
    ap.add_argument("--out", default=str(ROOT / "model" / "featherly.onnx"))
    ap.add_argument("--data-dir", default=str(ROOT / "archive"))
    ap.add_argument("--verify", action="store_true", help="only compare an existing ONNX file with Keras")
    args = ap.parse_args()
    model_dir = Path(args.model_dir)
    model_path = model_dir / "featherly_bird_model.keras"

    if args.verify:
        verify(model_path, Path(args.out), Path(args.data_dir), model_dir)
        return
    export(model_path, Path(args.out))
    # The demo page needs the class names and threshold next to the model.
    out_dir = Path(args.out).parent
    shutil.copy2(model_dir / "class_names.json", out_dir / "class_names.json")
    meta = json.loads((model_dir / "model_metadata.json").read_text(encoding="utf-8"))
    m = meta["metrics"]
    if "test" in m:   # v2 layout: separate scores for the original and Indian test sets
        info_metrics = {"test_accuracy": m["test"]["all"]["accuracy"],
                        "test_top3_accuracy": m["test"]["all"]["top3_accuracy"],
                        "test_accuracy_original_200": m["test"]["original_200"]["accuracy"],
                        "test_accuracy_indian": m["test"]["indian"]["accuracy"]}
    else:
        info_metrics = {"test_accuracy": m["test_accuracy"], "test_top3_accuracy": m["test_top3_accuracy"]}
    (out_dir / "model_info.json").write_text(json.dumps({
        "model_version": meta["model_version"],
        "input_size": meta["input"]["size"],
        "confidence_threshold": meta["confidence_threshold"]["value"],
        **info_metrics,
        "num_classes": meta["num_classes"],
        "test_images": sum(v["images"] for k, v in m["test"].items() if k != "all") if "test" in m else None,
    }, indent=2), encoding="utf-8")
    print(f"wrote class_names.json and model_info.json to {out_dir}")


if __name__ == "__main__":
    main()
