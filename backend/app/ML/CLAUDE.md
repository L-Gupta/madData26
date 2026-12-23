# backend/app/ML/

## Purpose
Prediction models: body frame, peak lean mass and time to reach it.

## Contents
- `features.py`: the inputs to the models, and body fat from a formula.
- `inference.py`: `predict` loads the models once and returns the result. `explain` needs the
  `shap` package, which isn't installed.
- `synth_data.py`: generates the training data.
- `train_all.py`: generates data and trains everything.
- `train_frame.py`: frame type: grouping, then a classifier that learns the groups.
- `train_peak.py`: peak lean mass.
- `train_timeline.py`: months needed.
- `data/`: the generated training data, `simulated_dataset.csv`.
- `models/`: the trained models and their scalers, as `.pkl` files.

## How it fits in
Used by `app/api/v1/prediction_routes.py`, which falls back to formulas if a model can't load.

## Gotchas
- All training data is invented by `synth_data.py`. Accuracy only shows how well the models
  learned those rules.
- The `.pkl` files work only with the library versions in `backend/requirements.txt`.
- `data/` and `models/` are ignored by git but their files are committed. Add new versions with
  `git add -f`.
- Loading a `.pkl` runs code. Never load one from an untrusted source.
- The input order in `inference.py` must match the training files.
