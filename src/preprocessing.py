"""Leak-free feature selection and fitted preprocessing construction."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from .config import BINARY_TARGET, IDENTIFIER_COLUMNS, MULTICLASS_TARGET

def feature_frame(data: pd.DataFrame, task: str = "binary") -> pd.DataFrame:
    # `attack_cat` reveals the binary attack state, so it is excluded for both tasks.
    # Multiclass additionally uses it as its prediction target.
    targets = [BINARY_TARGET, MULTICLASS_TARGET]
    features = data.drop(columns=[*targets, *IDENTIFIER_COLUMNS], errors="ignore").copy()
    numeric = features.select_dtypes(include="number").columns
    features[numeric] = features[numeric].replace([np.inf, -np.inf], np.nan)
    return features

def build_preprocessor(features: pd.DataFrame, scale_numeric: bool = True) -> ColumnTransformer:
    numeric = features.select_dtypes(include="number").columns.tolist()
    categorical = [c for c in features.columns if c not in numeric]
    numeric_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scaler", StandardScaler()))
    numeric_pipe = Pipeline(numeric_steps)
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("numeric", numeric_pipe, numeric),
        ("categorical", categorical_pipe, categorical),
    ], remainder="drop")

def feature_audit(data: pd.DataFrame) -> dict:
    """Facts used to document data quality before fitting (does not mutate data)."""
    features = feature_frame(data)
    numeric = features.select_dtypes(include="number")
    return {
        "numeric_features": numeric.columns.tolist(),
        "categorical_features": [c for c in features if c not in numeric.columns],
        "missing_values": data.isna().sum()[lambda x: x.gt(0)].to_dict(),
        "infinite_values": int(np.isinf(numeric.to_numpy()).sum()),
        "duplicate_records": int(data.duplicated().sum()),
        "constant_features": [c for c in features if features[c].nunique(dropna=False) <= 1],
        "excluded_leakage_or_identifier_columns": [*IDENTIFIER_COLUMNS, BINARY_TARGET, MULTICLASS_TARGET],
    }

def validate_prediction_columns(data: pd.DataFrame, expected_features: list[str]) -> pd.DataFrame:
    missing = sorted(set(expected_features) - set(data.columns))
    if missing:
        raise ValueError(f"Uploaded CSV is missing required feature columns: {', '.join(missing)}")
    return data.reindex(columns=expected_features)
