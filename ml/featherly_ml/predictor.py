"""
BirdPredictor: load the trained model once, then predict many images.

Used by the command-line script (ml/prediction/predict.py) and by the
FastAPI backend (backend/app/). Neither of them re-implements
preprocessing or the top-k logic.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import tensorflow as tf

from .preprocessing import load_image_bytes, load_image_file

DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[1] / "models"


def display_name(class_name: str) -> str:
    """'Black_footed_Albatross' -> 'Black footed Albatross'."""
    return class_name.replace("_", " ").strip()


@dataclass
class Prediction:
    index: int
    class_name: str
    common_name: str
    confidence: float  # 0.0 - 1.0


class BirdPredictor:
    def __init__(self, model_dir: str | Path = DEFAULT_MODEL_DIR, threshold: float | None = None):
        model_dir = Path(model_dir)
        self.model = tf.keras.models.load_model(model_dir / "featherly_bird_model.keras", compile=False)
        self.class_names: list[str] = json.loads((model_dir / "class_names.json").read_text(encoding="utf-8"))
        meta_path = model_dir / "model_metadata.json"
        self.metadata = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

        n_outputs = self.model.output_shape[-1]
        if n_outputs != len(self.class_names):
            raise ValueError(
                f"Model has {n_outputs} outputs but class_names.json has {len(self.class_names)} names."
            )

        # Below this confidence the answer is reported as "uncertain".
        # The recommended value is chosen on VALIDATION data by evaluate_model.py.
        self.threshold = threshold if threshold is not None else float(
            self.metadata.get("confidence_threshold", {}).get("value", 0.5)
        )
        self.model_version = self.metadata.get("model_version", "unknown")

    def _predict_array(self, image: np.ndarray, top_k: int) -> list[Prediction]:
        batch = np.expand_dims(image, axis=0)              # (1, 224, 224, 3)
        probs = self.model.predict(batch, verbose=0)[0]    # (num_classes,)
        top = np.argsort(probs)[::-1][:top_k]              # highest first
        return [
            Prediction(int(i), self.class_names[i], display_name(self.class_names[i]), float(probs[i]))
            for i in top
        ]

    def predict_file(self, path: str | Path, top_k: int = 3) -> list[Prediction]:
        return self._predict_array(load_image_file(str(path)), top_k)

    def predict_bytes(self, data: bytes, top_k: int = 3) -> list[Prediction]:
        return self._predict_array(load_image_bytes(data), top_k)

    def status(self, predictions: list[Prediction]) -> str:
        """'identified' if the top confidence reaches the threshold, else 'uncertain'.

        Note: this model only knows its 200 species. It cannot truly detect
        "this is not a bird"; a non-bird photo usually just gets a low
        confidence and is reported as uncertain.
        """
        if not predictions:
            return "unrecognized"
        return "identified" if predictions[0].confidence >= self.threshold else "uncertain"
