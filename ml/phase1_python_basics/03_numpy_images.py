"""
Phase 1 - Script 3: NumPy and images - the most important script in Phase 1.

To a neural network, an image is just a grid of numbers.
Concepts: NumPy arrays, shape, dtype, resizing, normalizing,
adding a batch dimension, softmax, argmax, top-3.

Requires: numpy, pillow   (pip install numpy pillow)
Run:  py ml/phase1_python_basics/03_numpy_images.py
"""

import numpy as np
from PIL import Image

# ---------------------------------------------------------------
# 1. NumPy arrays: fast grids of numbers
# ---------------------------------------------------------------
a = np.array([[1, 2, 3],
              [4, 5, 6]])
print("=== 1. NumPy basics ===")
print("array:\n", a)
print("shape:", a.shape)       # (rows, columns)
print("dtype:", a.dtype)       # type of every element
print("a * 2:\n", a * 2)       # math applies to every element at once

# ---------------------------------------------------------------
# 2. Make a synthetic "photo" so this script needs no downloads
# ---------------------------------------------------------------
# 300 pixels tall, 400 wide, 3 colour channels (Red, Green, Blue).
# Each value is 0-255. uint8 = "unsigned 8-bit integer" (0..255).
height, width = 300, 400
fake_photo = np.zeros((height, width, 3), dtype=np.uint8)
fake_photo[:, :, 1] = 160               # fill the Green channel: a green "background"
fake_photo[100:200, 150:250] = [139, 90, 43]   # a brown square: our "bird"

img = Image.fromarray(fake_photo)
print("\n=== 2. Image as numbers ===")
print("PIL image size (width, height):", img.size)
print("NumPy shape (height, width, channels):", fake_photo.shape)
print("Pixel at row 150, col 200 (inside the square):", fake_photo[150, 200])
print("Pixel at row 10,  col 10  (background):       ", fake_photo[10, 10])

# ---------------------------------------------------------------
# 3. Preprocess exactly like we will for EfficientNetB0
# ---------------------------------------------------------------
# a) Resize: the model expects a fixed input size, 224 x 224.
resized = img.resize((224, 224))
arr = np.array(resized)
print("\n=== 3. Preprocessing ===")
print("after resize:", arr.shape, arr.dtype)

# b) Normalize: many models want small floats (0.0-1.0) instead of 0-255.
#    NOTE: Keras' EfficientNet includes its own rescaling layer and expects
#    raw 0-255 values. We will handle that carefully in Phase 5; here we
#    learn the general idea.
normalized = arr.astype(np.float32) / 255.0
print("normalized min/max:", normalized.min(), normalized.max())

# c) Batch dimension: models process a *batch* of images at once.
#    One image of shape (224, 224, 3) becomes (1, 224, 224, 3).
batch = np.expand_dims(normalized, axis=0)
print("batch shape:", batch.shape)

# ---------------------------------------------------------------
# 4. Turning raw model scores into probabilities
# ---------------------------------------------------------------
# A network's last layer outputs raw scores ("logits"). Softmax turns
# them into probabilities that are all positive and add up to 1.
def softmax(scores):
    exps = np.exp(scores - np.max(scores))   # subtract max for numerical stability
    return exps / exps.sum()

class_names = ["Common Myna", "House Sparrow", "Indian Peafowl", "Rock Pigeon"]
logits = np.array([1.2, 3.1, 0.3, 2.0])      # MADE-UP scores for teaching
probs = softmax(logits)

print("\n=== 4. Softmax ===")
for name, p in zip(class_names, probs):
    print(f"{name:<15} {p:.3f}")
print("sum of probabilities:", round(float(probs.sum()), 6))

# argmax = index of the largest value
best = int(np.argmax(probs))
print("argmax ->", best, "->", class_names[best])

# Top-3: sort indices by probability, largest first
top3 = np.argsort(probs)[::-1][:3]
print("top-3:", [(class_names[i], round(float(probs[i]), 3)) for i in top3])
