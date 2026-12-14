"""
Featherly / Avestra AI backend (FastAPI).

Run from the project root:
    python -m uvicorn backend.app.main:app --reload --port 8000

Then open http://localhost:8000/docs for interactive API documentation.

Implemented now:  GET /health, POST /predict
Phase 7 (needs the PostgreSQL bird database): GET /birds, /birds/search, /birds/{id}
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .image_validation import read_and_validate
from .schemas import HealthResponse, PredictionOut, PredictResponse

# Reuse the exact preprocessing + prediction code from the ML project.
sys.path.insert(0, str(config.ML_DIR))
from featherly_ml.predictor import BirdPredictor  # noqa: E402

log = logging.getLogger("featherly")
state: dict = {"predictor": None, "load_error": None}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Load the model ONCE at startup (takes a few seconds), not per request.
    try:
        state["predictor"] = BirdPredictor(config.MODEL_DIR, threshold=config.CONFIDENCE_THRESHOLD)
        p = state["predictor"]
        log.warning("Model %s loaded: %d classes, threshold %.2f", p.model_version, len(p.class_names), p.threshold)
    except Exception as err:  # noqa: BLE001 - keep the API up so /health can report the problem
        state["load_error"] = str(err)
        log.error("Could not load model from %s: %s", config.MODEL_DIR, err)
    yield


app = FastAPI(title="Avestra AI API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def get_predictor() -> BirdPredictor:
    predictor = state["predictor"]
    if predictor is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The bird model isn't loaded. Check the server log.")
    return predictor


@app.get("/health", response_model=HealthResponse)
def health():
    p = state["predictor"]
    return HealthResponse(
        status="ok" if p else "model_not_loaded",
        model_loaded=p is not None,
        model_version=p.model_version if p else None,
        num_classes=len(p.class_names) if p else None,
        confidence_threshold=p.threshold if p else None,
    )


# A plain `def` (not async): FastAPI runs it in a worker thread, so the
# CPU-heavy model call doesn't block other requests.
@app.post("/predict", response_model=PredictResponse)
def predict(file: UploadFile = File(..., description="Bird photo: JPG, PNG or WEBP")):
    predictor = get_predictor()
    data = read_and_validate(file)
    try:
        preds = predictor.predict_bytes(data, top_k=config.TOP_K)
    except Exception:  # noqa: BLE001
        log.exception("Prediction failed")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This image couldn't be processed. Try another photo.") from None

    return PredictResponse(
        status=predictor.status(preds),
        predictions=[
            PredictionOut(
                bird_id=None,            # Phase 7: look up class_name in PostgreSQL
                class_name=p.class_name,
                common_name=p.common_name,
                scientific_name=None,    # Phase 7: from the database
                confidence=round(p.confidence, 4),
            )
            for p in preds
        ],
        bird=None,                       # Phase 7: full BirdDetail of the top prediction
        model_version=predictor.model_version,
    )


# ---- Bird information: needs the PostgreSQL database (Phase 7) ----
_NOT_READY = "The bird information database isn't set up yet (Phase 7)."


@app.get("/birds")
def list_birds():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_READY)


@app.get("/birds/search")
def search_birds(q: str = ""):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_READY)


@app.get("/birds/{bird_id}")
def get_bird(bird_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_READY)
