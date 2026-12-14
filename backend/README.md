# Avestra AI backend (FastAPI)

Serves the trained bird model to the website (and later the Android app).
It imports `ml/featherly_ml`, so preprocessing is identical to training.

## Run

Use the same virtual environment as the ML code (Python 3.13):

```powershell
C:\Users\piyus\.venvs\featherly\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000
```

Run these from the **project root** (the folder that contains `backend/` and `ml/`).
Open http://localhost:8000/docs to try the endpoints in the browser.

## Endpoints

| Method | Path | Status |
|---|---|---|
| GET | `/health` | ready: reports whether the model loaded |
| POST | `/predict` | ready: `multipart/form-data`, field `file` |
| GET | `/birds`, `/birds/search`, `/birds/{id}` | returns 501 until the PostgreSQL database exists (Phase 7) |

Response shapes follow `web/API_CONTRACT.md`. Until Phase 7, `/predict`
returns `bird_id: null`, `scientific_name: null` and `bird: null`, because
those come from the database. The website already handles these nulls (it
shows the result without a "View full profile" link).

## Connect the website

1. Start the backend (above).
2. Create `web/.env.local` containing `VITE_API_URL=http://localhost:8000`.
3. Restart `npm run dev` in `web/`.

The website's drag-and-drop flow then sends photos to the real model. No
frontend code changes are needed.

## Settings

Optional environment variables are listed in `backend/.env.example`
(allowed origins, upload limit, confidence threshold override).
