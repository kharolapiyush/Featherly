"""Backend settings, read from environment variables (see backend/.env.example)."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default).strip()


# Where the shared ML package (ml/featherly_ml) and trained model live.
ML_DIR = Path(_env("FEATHERLY_ML_DIR", str(PROJECT_ROOT / "ml")))
MODEL_DIR = Path(_env("FEATHERLY_MODEL_DIR", str(ML_DIR / "models")))

# Species information (built by species/build_species_info.py).
BIRDS_FILE = Path(_env("FEATHERLY_BIRDS_FILE", str(PROJECT_ROOT / "species" / "birds.json")))

# Comma-separated list of website origins allowed to call the API.
CORS_ORIGINS = [o.strip() for o in _env("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

# Keep in sync with the website's VITE_MAX_UPLOAD_MB.
MAX_UPLOAD_MB = float(_env("MAX_UPLOAD_MB", "10"))
MAX_UPLOAD_BYTES = int(MAX_UPLOAD_MB * 1024 * 1024)

# Optional override; otherwise the threshold chosen by evaluate_model.py is used.
_threshold = _env("CONFIDENCE_THRESHOLD", "")
CONFIDENCE_THRESHOLD = float(_threshold) if _threshold else None

TOP_K = int(_env("TOP_K", "3"))
