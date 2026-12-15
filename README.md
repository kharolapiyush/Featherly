# Featherly

AI-powered bird identification and species discovery platform using deep learning.
Upload a photo of a bird and Featherly predicts its species, with a confidence score
and the top three matches. The website is branded **Avestra AI**.

> Status: work in progress. The image model, prediction API and website work end to end.
> The bird information database (Phase 7) and the Android app are not built yet.

## Live demo

**[kharolapiyush.github.io/Featherly](https://kharolapiyush.github.io/Featherly/)**: try it with your own bird photos.

The demo runs the trained model **entirely in your browser** (ONNX Runtime Web), so photos are never uploaded
and no server is needed. The first identification downloads the 17 MB model; after that, each prediction takes
well under a second.

The exported ONNX model gives the same top answer as the original Keras model on all 2,374 test images
(checked with `ml/export/export_onnx.py --verify`). Browsers resize photos slightly differently from
TensorFlow, so confidence values in the demo can differ by a point or two, and close-call ("not sure")
results may list their guesses in a different order.

## Screenshots

All results below are real outputs of the trained model on photos from the held-out test set.

**Browser demo (GitHub Pages)**

<table>
  <tr>
    <td width="50%"><img src="screenshots/demo-result.png" alt="Demo identifying a Blue Jay with 99.1% confidence"></td>
    <td width="50%"><img src="screenshots/demo-uncertain.png" alt="Demo returning 'Not sure about this one' for a Painted Bunting below the 65% threshold"></td>
  </tr>
  <tr>
    <td align="center">A confident identification: Blue Jay, 99.1%</td>
    <td align="center">Below the 65% threshold the app says it is not sure and shows its best guesses</td>
  </tr>
</table>

<table>
  <tr>
    <td width="70%"><img src="screenshots/demo-home.png" alt="Demo start page with the photo drop zone"></td>
    <td width="30%"><img src="screenshots/demo-mobile.png" alt="Demo on a phone identifying a Mallard"></td>
  </tr>
  <tr>
    <td align="center">Start page: drag and drop, browse or paste a photo</td>
    <td align="center">Mobile layout</td>
  </tr>
</table>

**Website (React app with the FastAPI backend)**

<table>
  <tr>
    <td width="50%"><img src="screenshots/website-home.png" alt="Avestra AI website home page"></td>
    <td width="50%"><img src="screenshots/website-result.png" alt="Website identifying a Cardinal with 98% confidence through the backend"></td>
  </tr>
  <tr>
    <td align="center">Home page</td>
    <td align="center">Prediction from the <code>/predict</code> endpoint: Cardinal, 98%</td>
  </tr>
</table>

## Features

- **Drag-and-drop identification**: drop, browse or paste a photo, preview it, then click *Identify bird*
- **Confidence and top-3 predictions**; low-confidence results are shown as "not sure" instead of a confident wrong answer
- **200 bird species** recognised by an EfficientNetB0 transfer-learning model
- **Species facts** for every bird: scientific name, family and order, IUCN conservation status, lifespan where recorded, where it lives, diet and appearance, with links to the sources
- **REST API** (FastAPI) shared by the website and, later, the mobile app
- **Explore, Recent identifications and Favourites** pages (history and favourites are stored in the browser for now)
- **Responsive design** for desktop, tablet and mobile

## Species information

Each identified bird comes with a short profile. The facts are collected by
[`species/build_species_info.py`](species/build_species_info.py) from public sources, not written by hand,
and every profile links to them:

| Fact | Source | Species covered |
|---|---|---|
| Scientific name, family, order | Wikidata | 200 / 200 |
| Conservation status (IUCN Red List category) | Wikidata, else the Wikipedia infobox | 196 / 200 |
| Description, where it lives, diet, appearance | Excerpts from the English Wikipedia article (CC BY-SA 4.0) | 200 / 152 / 127 / 192 |
| Maximum recorded lifespan (wild or captive) | [AnAge](https://genomics.senescence.info/species/), Human Ageing Genomic Resources[^anage] | 154 / 200 |
| Lifespan sentence | Quoted from the Wikipedia article | 38 / 200 |
| Photo with author and licence | Wikimedia Commons | 200 / 200 |

A "How rare is it?" meter turns the IUCN category into plain words, from *Not rare* (Least Concern: "widespread
and abundant") to *Extremely rare* (Critically Endangered). 174 of the 200 species are Least Concern.

Missing facts are left empty, never estimated. The conservation status describes **extinction risk**,
not how often you will see the bird: a Least Concern species can still be hard to find where you live.
The 4 species without a status are three genus-level classes (IUCN assesses species) and Spotted Catbird.

The output is `species/birds.json`, used by both the backend and the browser demo.

[^anage]: Tacutu R. et al. (2013) Human Ageing Genomic Resources: integrated databases and tools for the
    biology and genetics of ageing. *Nucleic Acids Research* 41(D1): D1027–D1033. AnAge is free to use with
    this citation; only the lifespan values are stored here. To rebuild, download the AnAge dataset and put
    `anage_data.txt` in `species/.cache/`.
`species/match_report.tsv` lists which article each class was matched to, for review.
To rebuild it (about 5 minutes, any Python 3.10+):

```bash
py species/build_species_info.py
```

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

![Training and validation accuracy and loss per epoch](ml/evaluation/results/training_curves.png)

Validation accuracy levels off at about 72% while training accuracy keeps rising. Fine-tuning (after the dashed line)
made validation loss worse, so the model saved before fine-tuning is the one used.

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
├── index.html               GitHub Pages demo (runs the model in the browser)
├── model/                   ONNX model + class names used by the demo
├── samples/                 optional example photos for the demo
├── screenshots/             images used in this README
├── species/                 species facts (birds.json) and the script that builds it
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

## GitHub Pages demo

The static demo is [`index.html`](index.html) at the root of the repository, plus the model exported to ONNX in [`model/`](model/).

**Publish it:** on GitHub, open **Settings → Pages**, set *Source* to **Deploy from a branch**,
choose branch **main** and folder **/ (root)**, then click **Save**. The site appears at
`https://kharolapiyush.github.io/Featherly/` within a few minutes.

**Preview locally:**

```powershell
python -m http.server 8090     # from the project root, then open http://localhost:8090
```

**After retraining**, re-export the model for the demo and check it against Keras:

```powershell
python ml/export/export_onnx.py           # writes model/featherly.onnx, class_names.json, model_info.json
python ml/export/export_onnx.py --verify  # compares ONNX with Keras on the test set
```

**Example photos (optional):** put your own photos in `samples/` and list them in
`samples/samples.json`, e.g. `[{ "file": "robin.jpg", "label": "Garden visitor" }]`.
They appear as clickable examples under the upload area. Only add photos you have the right to publish.

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Model status, version, number of classes, threshold |
| POST | `/predict` | Upload an image (`file` field); returns status and top-3 predictions |
| GET | `/birds?limit=&offset=` | All 200 species, alphabetical |
| GET | `/birds/search?q=` | Search by common name, scientific name, family or order |
| GET | `/birds/{id}` | Full species profile |

Example `/predict` response:

```json
{
  "status": "identified",
  "predictions": [
    { "bird_id": 42, "class_name": "Cardinal", "common_name": "Cardinal",
      "scientific_name": "Cardinalis cardinalis", "confidence": 0.9824 },
    { "bird_id": 194, "class_name": "Worm_eating_Warbler", "common_name": "Worm-eating Warbler",
      "scientific_name": "Helmitheros vermivorum", "confidence": 0.0023 }
  ],
  "bird": {
    "id": 42, "common_name": "Cardinal", "scientific_name": "Cardinalis cardinalis",
    "family": "Cardinalidae", "order": "Passeriformes",
    "conservation_status": { "code": "LC", "assessed": null, "source": "Wikidata" },
    "lifespan": { "text": "The oldest wild cardinal banded by researchers lived at least 15 years and 9 months, ...", "source": "Wikipedia" },
    "distribution": "Northern cardinals are numerous across the eastern United States ...",
    "sources": [ { "name": "Wikipedia: Northern cardinal (CC BY-SA 4.0)", "url": "https://en.wikipedia.org/wiki/Northern_cardinal" } ]
  },
  "model_version": "efficientnetb0-20261214"
}
```

The full contract is in [`web/API_CONTRACT.md`](web/API_CONTRACT.md).

## Roadmap

- [x] Dataset inspection and validation
- [x] Transfer-learning model, evaluation and confidence threshold
- [x] FastAPI prediction backend
- [x] React website with drag-and-drop identification
- [x] Species facts for all 200 birds (taxonomy, conservation status, lifespan, range, diet), with sources
- [x] Bird profile and Explore pages backed by the API
- [ ] Move species data into PostgreSQL; add local-language names and range maps
- [ ] Flutter Android app using the same API
- [ ] Camera capture, user accounts, server-side history
- [x] In-browser demo on GitHub Pages (ONNX Runtime Web)
- [ ] Offline prediction on Android (TensorFlow Lite)

## Dataset

Training used a dataset of about 11,800 images of 200 bird species, split into `Train/` (9,414) and `Test/` (2,374).
The file names match the Caltech-UCSD Birds-200-2011 (CUB-200-2011) dataset. Its images are intended for
non-commercial research and education. The dataset is not redistributed in this repository.

## Author

[@kharolapiyush](https://github.com/kharolapiyush)
