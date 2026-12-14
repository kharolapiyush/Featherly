"""
Image preprocessing shared by training, evaluation and prediction.

THE most common bug in deployed image models is preparing images one way
during training and a different way during prediction. Keeping a single
function here avoids that.

EfficientNetB0 in Keras contains its own Rescaling + Normalization layers,
so it expects RAW pixel values in the range 0-255 (float32). We therefore
do NOT divide by 255 here. (Doing so would silently ruin accuracy.)
"""

import numpy as np
import tensorflow as tf

IMAGE_SIZE = (224, 224)  # (height, width) expected by EfficientNetB0


def decode_and_resize(image_bytes: tf.Tensor) -> tf.Tensor:
    """JPEG/PNG/WEBP bytes -> float32 tensor (224, 224, 3), values 0-255.

    channels=3 converts greyscale (8 images in our dataset) and RGBA to RGB.
    """
    image = tf.io.decode_image(image_bytes, channels=3, expand_animations=False)
    image = tf.image.resize(image, IMAGE_SIZE, method="bilinear", antialias=True)
    return tf.cast(image, tf.float32)


def load_image_file(path: str) -> np.ndarray:
    """Read an image file from disk -> numpy array (224, 224, 3)."""
    return decode_and_resize(tf.io.read_file(path)).numpy()


def load_image_bytes(data: bytes) -> np.ndarray:
    """Raw uploaded bytes (e.g. from FastAPI) -> numpy array (224, 224, 3)."""
    return decode_and_resize(tf.constant(data)).numpy()
