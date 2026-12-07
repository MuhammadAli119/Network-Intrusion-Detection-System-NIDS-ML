"""Leak-free feature selection and fitted preprocessing construction."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from .config import BINARY_TARGET, IDENTIFIER_COLUMNS, MULTICLASS_TARGET

def feature_frame(data: pd.DataFrame, task: str = "binary") -> pd.DataFrame:
    targets = [BINARY_TARGET] if task == "binary" else [BINARY_TARGET, MULTICLASS_TARGET]
    features = data.drop(columns=[*targets, *IDENTIFIER_COLUMNS], errors="ignore").copy()
    numeric = features.select_dtypes(include="number").columns
    features[numeric] = features[numeric].replace([np.inf, -np.inf], np.nan)
    return features

def build_preprocessor(features: pd.DataFrame) -> ColumnTransformer:
    numeric = features.select_dtypes(include="number").columns.tolist()
    categorical = [c for c in features.columns if c not in numeric]
    numeric_pipe = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("numeric", numeric_pipe, numeric),
        ("categorical", categorical_pipe, categorical),
    ], remainder="drop")

def validate_prediction_columns(data: pd.DataFrame, expected_features: list[str]) -> pd.DataFrame:
    missing = sorted(set(expected_features) - set(data.columns))
    if missing:
        raise ValueError(f"Uploaded CSV is missing required feature columns: {', '.join(missing)}")
    return data.reindex(columns=expected_features)
