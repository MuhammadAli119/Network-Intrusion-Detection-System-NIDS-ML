"""Prediction functions for one record or an uploaded CSV."""
from pathlib import Path
import joblib
import pandas as pd
from .config import BINARY_MODEL_PATH, MULTICLASS_MODEL_PATH
from .preprocessing import validate_prediction_columns

def load_model(task: str = "binary"):
    path = BINARY_MODEL_PATH if task == "binary" else MULTICLASS_MODEL_PATH
    if not path.exists():
        raise FileNotFoundError(f"No saved {task} model at {path}. Run: python main.py --task train")
    return joblib.load(path)

def predict_dataframe(data: pd.DataFrame, task: str = "binary") -> pd.DataFrame:
    model = load_model(task)
    expected = list(model.feature_names_in_)
    X = validate_prediction_columns(data, expected)
    result = data.copy()
    raw = model.predict(X)
    if task == "binary":
        result["prediction"] = pd.Series(raw, index=data.index).map({0: "Benign", 1: "Attack"}).fillna(pd.Series(raw, index=data.index).astype(str))
    else:
        result["attack_category_prediction"] = raw
    if hasattr(model, "predict_proba"):
        result["prediction_confidence"] = model.predict_proba(X).max(axis=1)
    return result

def predict_csv(path: str | Path, task: str = "binary") -> pd.DataFrame:
    return predict_dataframe(pd.read_csv(path), task)
