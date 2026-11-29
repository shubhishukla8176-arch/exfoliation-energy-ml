# Models

`selected_pipeline.joblib` is the fixed combined XGBoost pipeline chosen by five-fold grouped cross-validation. `selected_model.json` records its settings. Load it with `scripts/predict.py`, no retraining needed.

The file with all twelve tuned pipelines is about 35 MB and is not tracked. Re-run notebook 09 to recreate it.
