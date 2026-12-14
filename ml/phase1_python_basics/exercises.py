"""
Phase 1 - Exercises. Fill in each TODO, then run:

    py ml/phase1_python_basics/exercises.py

Each exercise has a check (assert). If your answer is wrong you will see
an AssertionError telling you which exercise failed. When all pass, the
script prints "All Phase 1 exercises passed".

Try them yourself before asking for help. Hints are in the comments.
"""

import numpy as np


# Exercise 1 - dictionaries
# Return the Hindi name from a bird dict, or "unknown" if there is none.
# Hint: dict.get() with a default, used twice.
def hindi_name(bird):
    # TODO
    pass


# Exercise 2 - loops / lists
# Given {"class name": image_count}, return the class names whose count is
# below min_images, sorted alphabetically.
def small_classes(counts, min_images):
    # TODO
    pass


# Exercise 3 - NumPy shapes
# Take an image array of shape (H, W, 3) with values 0-255 and return a
# float32 array of shape (1, H, W, 3) with values 0.0-1.0.
def to_model_input(image_array):
    # TODO
    pass


# Exercise 4 - top-k
# Return the k (name, probability) pairs with the highest probability,
# highest first.  Hint: np.argsort, then reverse.
def top_k(class_names, probs, k=3):
    # TODO
    pass


# Exercise 5 - errors
# Return True if the file name ends with .jpg/.jpeg/.png (any capitalisation),
# otherwise raise ValueError.
def check_extension(filename):
    # TODO
    pass


# ------------------------- checks (do not edit) -------------------------
if __name__ == "__main__":
    assert hindi_name({"native_names": {"Hindi": "Mor"}}) == "Mor", "Ex 1"
    assert hindi_name({"native_names": {}}) == "unknown", "Ex 1 (missing Hindi)"
    assert hindi_name({}) == "unknown", "Ex 1 (no native_names)"

    assert small_classes({"B": 3, "A": 1, "C": 50}, 10) == ["A", "B"], "Ex 2"

    out = to_model_input(np.full((5, 4, 3), 255, dtype=np.uint8))
    assert out is not None and out.shape == (1, 5, 4, 3), "Ex 3 (shape)"
    assert out.dtype == np.float32 and float(out.max()) == 1.0, "Ex 3 (values)"

    res = top_k(["a", "b", "c", "d"], np.array([0.1, 0.5, 0.15, 0.25]), k=2)
    assert [n for n, _ in res] == ["b", "d"], "Ex 4"

    assert check_extension("Sparrow.JPG") is True, "Ex 5"
    try:
        check_extension("bird.gif")
        raise AssertionError("Ex 5 (should raise ValueError for .gif)")
    except ValueError:
        pass

    print("All Phase 1 exercises passed")
