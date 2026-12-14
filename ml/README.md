# Featherly ML

Bird-species classifier: EfficientNetB0 (ImageNet weights) with a new
200-species head, trained on `archive/` (CUB-style, 200 North American species).

## Results (model `efficientnetb0-20261214`)

| Split | Images | Accuracy | Top-3 |
|---|---|---|---|
| Train (no augmentation) | 8,030 | 95.3% | |
| Validation (15% of Train) | 1,383 | 71.8% | 87.8% |
| **Test (held out)** | **2,374** | **73.4%** | **88.7%** |

Test macro F1: 0.732. Confidence threshold 0.65, chosen on validation:
on the test set it accepts 59% of photos, and 92% of those are correct.
The rest are reported as "uncertain". Details: `evaluation/results/`.

The large train/validation gap means the model overfits. Fine-tuning made
it worse, so the selected model is the head-only stage-1 model
(see `models/model_metadata.json` → `selected_checkpoint`).

## Setup

```powershell
py -3.13 -m venv C:\Users\piyus\.venvs\featherly
C:\Users\piyus\.venvs\featherly\Scripts\Activate.ps1
python -m pip install -r ml/requirements.txt
```

The venv lives outside OneDrive on purpose (TensorFlow is about 1 GB).
TensorFlow has no GPU support on native Windows, so training runs on the CPU.

## Scripts (run from the project root, venv active)

```powershell
python ml/data/inspect_dataset.py               # dataset checks
python ml/training/train_bird_model.py --smoke  # 1-minute speed test
python ml/training/train_bird_model.py          # full training (~55 min on CPU)
python ml/evaluation/evaluate_model.py          # test-set evaluation + plots
python ml/prediction/predict.py path\to\bird.jpg
```

## Files

```
featherly_ml/preprocessing.py   one preprocessing function used everywhere
featherly_ml/predictor.py       BirdPredictor (used by predict.py and the backend)
models/featherly_bird_model.keras   trained model (not in git, 20 MB)
models/class_names.json         output index -> class name, training order
models/model_metadata.json      settings, metrics, threshold
models/training_history.json    per-epoch metrics
```

The model files (`*.keras`) are git-ignored. Back them up separately, or
re-create them with the training script.
