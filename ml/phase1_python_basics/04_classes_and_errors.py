"""
Phase 1 - Script 4: Classes, modules and error handling.

Concepts: class, __init__, methods, self, raising and catching exceptions.

Why: the backend will hold ONE loaded model in memory and reuse it for
every request. A class is a neat way to bundle "the model + the class
names + the predict logic" together. And users WILL upload broken files,
so we must handle errors instead of crashing the server.

Run:  py ml/phase1_python_basics/04_classes_and_errors.py
"""

from pathlib import Path

import numpy as np


class InvalidImageError(Exception):
    """Our own error type, so callers can catch exactly this problem."""


class BirdPredictor:
    """A stand-in for the real predictor we will build in Phase 8.

    The 'model' here is fake (random numbers). The STRUCTURE is what
    matters: load once in __init__, then call predict() many times.
    """

    ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

    def __init__(self, class_names, threshold=0.6):
        # __init__ runs once when we create the object.
        # 'self' is the object itself; self.x stores data on it.
        self.class_names = class_names
        self.threshold = threshold
        self.rng = np.random.default_rng(seed=42)   # fixed seed -> same output each run
        print(f"Predictor ready with {len(class_names)} classes")

    def validate(self, filename):
        suffix = Path(filename).suffix.lower()
        if suffix not in self.ALLOWED_EXTENSIONS:
            # 'raise' stops this function and reports a problem upward
            raise InvalidImageError(
                f"'{filename}' is not a supported image type {sorted(self.ALLOWED_EXTENSIONS)}"
            )

    def predict(self, filename):
        self.validate(filename)
        # FAKE model output: random probabilities that sum to 1
        probs = self.rng.dirichlet(np.ones(len(self.class_names)))
        best = int(np.argmax(probs))
        confidence = float(probs[best])
        label = self.class_names[best] if confidence >= self.threshold else "Unknown"
        return {"filename": filename, "label": label, "confidence": round(confidence, 3)}


predictor = BirdPredictor(["Common Myna", "House Sparrow", "Indian Peafowl"])

uploads = ["garden_bird.jpg", "notes.pdf", "pigeon.PNG"]

for name in uploads:
    try:
        result = predictor.predict(name)
        print("OK   ", result)
    except InvalidImageError as err:
        # We caught the problem; the loop keeps going instead of crashing.
        print("ERROR", err)
