# Featherly

AI-powered bird identification and species discovery platform using deep learning.
Upload a photo of a bird and Featherly predicts its species, with a confidence score
and the top three matches. It knows **296 species**: 200 mostly North American birds and
96 common birds of India (peafowl, mynas, bulbuls, kingfishers, kites and more). The website is branded **Avestra AI**.

> Status: work in progress. The image model, prediction API, species facts and website work end to end.
> The Android app is not built yet.

## Live demo

**[kharolapiyush.github.io/Featherly](https://kharolapiyush.github.io/Featherly/)**: try it with your own bird photos.

The demo runs the trained model **entirely in your browser** (ONNX Runtime Web), so photos are never uploaded
and no server is needed. The first identification downloads the 45 MB model; after that, each prediction takes
well under a second.

The exported ONNX model is checked against the original Keras model with `ml/export/export_onnx.py --verify`. Browsers resize photos slightly differently from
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
- **296 bird species** (200 original + 96 Indian) recognised by a fine-tuned EfficientNetB3 model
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
| Scientific name, family, order | Wikidata | 296 / 296 |
| Conservation status (IUCN Red List category) | Wikidata, else the Wikipedia infobox | 288 / 296 |
| Description, where it lives, diet, appearance | Excerpts from the English Wikipedia article (CC BY-SA 4.0) | 296 / 229 / 163 / 286 |
| Maximum recorded lifespan (wild or captive) | [AnAge](https://genomics.senescence.info/species/), Human Ageing Genomic Resources[^anage] | 191 / 296 (wild or captive record, plus quoted text) |
| Photo with author and licence | Wikimedia Commons | 296 / 296 |

A "How rare is it?" meter turns the IUCN category into plain words, from *Not rare* (Least Concern: "widespread
and abundant") to *Extremely rare* (Critically Endangered). Most species in the app are Least Concern.

Missing facts are left empty, never estimated. The conservation status describes **extinction risk**,
not how often you will see the bird: a Least Concern species can still be hard to find where you live.
The 8 species without a status are genus-level classes (IUCN assesses species) or recently split species
that Wikidata does not yet list a category for.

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

**Model v2** (current): EfficientNetB3 at 300×300 px, 296 classes. Measured on held-out test sets that were
never used for training or for choosing settings.

| Test set | Images | Accuracy | Top-3 accuracy | Macro F1 |
|---|---|---|---|---|
| Original 200 species | 2,374 | **78.8%** | 91.3% | 0.804 |
| 96 Indian species (+4 shared) | 2,952 | **65.5%** | 79.5% | 0.656 |
| All | 5,326 | 71.4% | 84.8% | 0.748 |

For comparison, model v1 (EfficientNetB0, 200 species) scored 73.4% on the same original test set.

How v2 got there (each step was decided on **validation** data, original 200 species):

| Step | Validation accuracy |
|---|---|
| v1: EfficientNetB0, head trained on frozen features | 72.3% |
| EfficientNetB3 instead of B0 ([backbone comparison](ml/experiments/backbone_comparison.json)) | 76.6% |
| + fine-tune block6, block7 and top_conv ([experiment](ml/experiments/finetune_top_blocks.json)) | 79.6% |

Fine-tuning on a CPU: the frozen lower half of the network runs once per photo and its output is cached;
only the top blocks and the classifier are then trained (8 epochs, about 1.5 hours on a Ryzen 5 5600H).

- **Confidence threshold: 0.90**, chosen on validation (lowest threshold where at least 90% of accepted photos
  are correct). On the test set it accepts 63% of photos, and 91% of those are correct. Below it, the app says
  "not sure" and shows its top 3 guesses.
- Hardest Indian species: Large-billed Crow, Brown Shrike, Indian Cormorant, Jungle Myna and Shikra (38–43%),
  mostly confused with close relatives. Per-species scores: [`ml/models/v2/indian_per_class_test.json`](ml/models/v2/indian_per_class_test.json).
- **Indian Peafowl:** 18 of 29 test photos correct. All 18 clear photos of a peacock or peahen were recognised;
  the 11 misses were tiny, distant birds in grass or trees, or a single feather.

**Limitations:** the Indian test photos are real iNaturalist field photos (often distant, partly hidden or blurry),
so they are much harder than the curated original dataset. The model only knows these 296 species; other birds,
or photos with no bird, usually come back as "not sure". Accuracy on your own phone photos will vary.

v1 reports, confusion matrix and training curves: [`ml/evaluation/results/`](ml/evaluation/results/).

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
| Model | Python 3.13, TensorFlow 2.22 / Keras 3, EfficientNetB3 (fine-tuned), scikit-learn |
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

Model files (`*.keras`) are not stored in git, so create them once. Model v2 (recommended):

```powershell
python ml/data/collect_inaturalist.py --species 100 --per-species 200   # Indian bird photos (about 1.5 h)
python ml/data/check_indian_birds.py                                     # remove duplicates
python ml/training/train_v2_indian.py                                    # train v2 (about 2.5 h on CPU)
```

Model v1 (200 species only): `python ml/training/train_bird_model.py` (about 55 min).
The backend, `run.bat` and the predictor use `ml/models/v2/` automatically when it exists.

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
python ml/export/export_onnx.py --model-dir ml/models/v2           # writes model/featherly.onnx, class_names.json, model_info.json
python ml/export/export_onnx.py --model-dir ml/models/v2 --verify  # compares ONNX with Keras on the test set
```

**Example photos (optional):** put your own photos in `samples/` and list them in
`samples/samples.json`, e.g. `[{ "file": "robin.jpg", "label": "Garden visitor" }]`.
They appear as clickable examples under the upload area. Only add photos you have the right to publish.

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Model status, version, number of classes, threshold |
| POST | `/predict` | Upload an image (`file` field); returns status and top-3 predictions |
| GET | `/birds?limit=&offset=` | All 296 species, alphabetical |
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
- [x] 96 common Indian species from iNaturalist; fine-tuned EfficientNetB3 (model v2)
- [x] Species facts for all 296 birds (taxonomy, conservation status, lifespan, range, diet), with sources
- [x] Bird profile and Explore pages backed by the API
- [ ] Move species data into PostgreSQL; add local-language names and range maps
- [ ] Flutter Android app using the same API
- [ ] Camera capture, user accounts, server-side history
- [x] In-browser demo on GitHub Pages (ONNX Runtime Web)
- [ ] Offline prediction on Android (TensorFlow Lite)

## Dataset

**Original 200 species:** about 11,800 images split into `Train/` (9,414) and `Test/` (2,374). The file names
match the Caltech-UCSD Birds-200-2011 (CUB-200-2011) dataset. Its images are intended for non-commercial
research and education.

**Indian species:** 20,000 research-grade photos of the 100 most-observed bird species in India, from
[iNaturalist](https://www.inaturalist.org), downloaded by [`ml/data/collect_inaturalist.py`](ml/data/collect_inaturalist.py).
Only Creative Commons photos are used (CC0, CC BY, CC BY-NC, CC BY-SA, CC BY-NC-SA). At most 3 photos per
observer per species, and train/validation/test are split **by observer** (70/15/15) so the same person's photos
never appear in both training and test. 88 duplicate or unreadable photos were removed
([`check_indian_birds.py`](ml/data/check_indian_birds.py)); 19,912 remain. 4 of the 100 species were already in the
original 200 and add photos to those classes. Every photo's licence, author and source observation is listed in
[`ml/data/indian_birds_manifest.csv`](ml/data/indian_birds_manifest.csv).

Neither dataset's images are redistributed in this repository.

## Author

[@kharolapiyush](https://github.com/kharolapiyush)
