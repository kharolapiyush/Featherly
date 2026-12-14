# Featherly

AI-powered bird identification and species discovery platform using deep learning.
Upload a photo of a bird and Featherly predicts its species, with a confidence score
and the top three matches. The website is branded **Avestra AI**.

> Status: work in progress. The image model, prediction API and website work end to end.
> The bird information database (Phase 7) and the Android app are not built yet.

## Features

- **Drag-and-drop identification**: drop, browse or paste a photo, preview it, then click *Identify bird*
- **Confidence and top-3 predictions**; low-confidence results are shown as "not sure" instead of a confident wrong answer
- **200 bird species** recognised by an EfficientNetB0 transfer-learning model
- **REST API** (FastAPI) shared by the website and, later, the mobile app
- **Explore, Recent identifications and Favourites** pages (history and favourites are stored in the browser for now)
- **Responsive design** for desktop, tablet and mobile

## Model results

Measured on the held-out test set, which was never used for training or for choosing settings.

| Split | Images | Accuracy | Top-3 accuracy |
|---|---|---|---|
| Train (no augmentation) | 8,030 | 95.3% | |
| Validation | 1,383 | 71.8% | 87.8% |
| **Test** | **2,374** | **73.4%** | **88.7%** |

- Macro F1 on test: **0.732**
- Confidence threshold: **0.65**, chosen on validation data. On the test set it accepts 59% of photos, and 92% of those are correct.
- Training: about 55 minutes on CPU (AMD Ryzen 5 5600H). TensorFlow has no GPU support on native Windows.
- Most errors are between look-alike species (e.g. Fish Crow vs American Crow, terns, gulls, sparrows).

Full reports, the confusion matrix and the training curves are in [`ml/evaluation/results/`](ml/evaluation/results/).

**Limitations:** the model only knows the 200 (mostly North American) species it was trained on.
Photos of other species, or of no bird at all, cannot be identified correctly; they usually come back as low confidence.
Real-world phone photos will score lower than this curated test set.

## Architecture

```
React website (web/)  ──►  FastAPI backend (backend/)  ──►  TensorFlow model (ml/models/)
                                   │
                                   └──►  PostgreSQL bird database (Phase 7, planned)
```

The backend imports the same preprocessing code used in training (`ml/featherly_ml/`),
so images are prepared identically during training and prediction.

## Tech stack

| Part | Technology |
|---|---|
| Model | Python 3.13, TensorFlow 2.22 / Keras 3, EfficientNetB0, scikit-learn |
| Backend | FastAPI, Uvicorn, Pillow |
| Website | React 19, TypeScript, Vite, Tailwind CSS 4, Lucide icons |
| Database | PostgreSQL (planned) |
| Mobile | Flutter (planned) |

## Project structure

```
Featherly/
├── run.bat                  double-click launcher (Windows)
├── ml/
│   ├── data/                dataset inspection script and report
│   ├── training/            train_bird_model.py
│   ├── evaluation/          evaluate_model.py and results/
│   ├── prediction/          predict.py (command line)
│   ├── featherly_ml/        shared preprocessing + BirdPredictor
│   ├── models/              class names, metadata, history (model file not in git)
│   └── phase1_python_basics/  Python practice scripts
├── backend/                 FastAPI app (/health, /predict)
└── web/                     React + TypeScript website
```

## Getting started (Windows)

### Requirements

- Python 3.13
- Node.js 20 or newer
- The bird image dataset in `archive/Train` and `archive/Test` (one folder per species; not included in this repository)

### 1. Python environment

```powershell
py -3.13 -m venv $env:USERPROFILE\.venvs\featherly
& "$env:USERPROFILE\.venvs\featherly\Scripts\Activate.ps1"
python -m pip install -r ml/requirements.txt -r backend/requirements.txt
```

The environment is kept outside the project folder because TensorFlow is about 1 GB.

### 2. Train the model

The trained model file (`ml/models/featherly_bird_model.keras`, 20 MB) is not stored in git, so create it once:

```powershell
python ml/data/inspect_dataset.py           # check the dataset
python ml/training/train_bird_model.py      # train (about 55 min on CPU)
python ml/evaluation/evaluate_model.py      # evaluate on the test set
```

### 3. Run the app

Double-click **`run.bat`**. It starts the backend and the website, waits until both are ready, and opens
http://localhost:5173. Close the two "Avestra AI" windows to stop.

Without a trained model, the website still opens in a clearly labelled **demo mode** that uses sample data.

<details>
<summary>Run manually instead</summary>

```powershell
# terminal 1: backend (from the project root, venv active)
python -m uvicorn backend.app.main:app --port 8000

# terminal 2: website
cd web
npm install
$env:VITE_API_URL = "http://localhost:8000"
npm run dev
```

API documentation: http://localhost:8000/docs
</details>

### Predict from the command line

```powershell
python ml/prediction/predict.py path\to\bird.jpg
```

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Model status, version, number of classes, threshold |
| POST | `/predict` | Upload an image (`file` field); returns status and top-3 predictions |
| GET | `/birds`, `/birds/search`, `/birds/{id}` | Bird information (returns 501 until Phase 7) |

Example `/predict` response:

```json
{
  "status": "identified",
  "predictions": [
    { "class_name": "Cardinal", "common_name": "Cardinal", "confidence": 0.9824, "bird_id": null, "scientific_name": null },
    { "class_name": "Worm_eating_Warbler", "common_name": "Worm eating Warbler", "confidence": 0.0023, "bird_id": null, "scientific_name": null }
  ],
  "bird": null,
  "model_version": "efficientnetb0-20261214"
}
```

The full contract is in [`web/API_CONTRACT.md`](web/API_CONTRACT.md).

## Roadmap

- [x] Dataset inspection and validation
- [x] Transfer-learning model, evaluation and confidence threshold
- [x] FastAPI prediction backend
- [x] React website with drag-and-drop identification
- [ ] PostgreSQL bird database: scientific names, native names, taxonomy, range, conservation status
- [ ] Bird profile pages backed by the database
- [ ] Flutter Android app using the same API
- [ ] Camera capture, user accounts, server-side history
- [ ] Offline prediction with TensorFlow Lite

## Dataset

Training used a dataset of about 11,800 images of 200 bird species, split into `Train/` (9,414) and `Test/` (2,374).
The file names match the Caltech-UCSD Birds-200-2011 (CUB-200-2011) dataset. Its images are intended for
non-commercial research and education. The dataset is not redistributed in this repository.

## Author

[@kharolapiyush](https://github.com/kharolapiyush)
