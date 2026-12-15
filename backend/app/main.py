"""
Featherly / Avestra AI backend (FastAPI).

Run from the project root:
    python -m uvicorn backend.app.main:app --reload --port 8000

Then open http://localhost:8000/docs for interactive API documentation.

Endpoints: GET /health, POST /predict, GET /birds, /birds/search, /birds/{id}
Species information comes from species/birds.json (see backend/app/birds.py).
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .birds import BirdStore
from .image_validation import read_and_validate
from .schemas import HealthResponse, PredictionOut, PredictResponse

# Reuse the exact preprocessing + prediction code from the ML project.
sys.path.insert(0, str(config.ML_DIR))
from featherly_ml.predictor import BirdPredictor  # noqa: E402

log = logging.getLogger("featherly")
state: dict = {"predictor": None, "load_error": None, "birds": None}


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
    try:
        state["birds"] = BirdStore(config.BIRDS_FILE)
        log.warning("Species information loaded: %d birds", len(state["birds"].by_id))
    except Exception as err:  # noqa: BLE001 - predictions still work without it
        log.error("Could not load species information from %s: %s", config.BIRDS_FILE, err)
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

    birds: BirdStore | None = state["birds"]
    records = [birds.by_class.get(p.class_name) if birds else None for p in preds]
    result_status = predictor.status(preds)
    return PredictResponse(
        status=result_status,
        predictions=[
            PredictionOut(
                bird_id=r["id"] if r else None,
                class_name=p.class_name,
                common_name=r["common_name"] if r else p.common_name,
                scientific_name=r.get("scientific_name") if r else None,
                confidence=round(p.confidence, 4),
            )
            for p, r in zip(preds, records)
        ],
        # Full profile only when the model is confident about the top species.
        bird=birds.detail(records[0]) if birds and records and records[0] and result_status == "identified" else None,
        model_version=predictor.model_version,
    )


# ---- Species information ----
def get_birds() -> BirdStore:
    birds = state["birds"]
    if birds is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Species information isn't loaded. Check the server log.")
    return birds


@app.get("/birds")
def list_birds(limit: int = Query(48, ge=1, le=200), offset: int = Query(0, ge=0)):
    birds = get_birds()
    return birds.page(birds.ordered, limit, offset)


@app.get("/birds/search")
def search_birds(q: str = "", limit: int = Query(48, ge=1, le=200), offset: int = Query(0, ge=0)):
    birds = get_birds()
    return birds.page(birds.search(q), limit, offset)


@app.get("/birds/{bird_id}")
def get_bird(bird_id: int):
    birds = get_birds()
    record = birds.by_id.get(bird_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No bird with this id.")
    return birds.detail(record)
