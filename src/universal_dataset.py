"""Conservative, local evaluation utilities for non-UNSW network-flow CSVs.

This module deliberately separates schema recognition from model compatibility.
Recognising a CICIDS/NSL-KDD-shaped file does *not* make it safe to feed into a
UNSW-NB15 model.  Only an all-feature, unit-compatible mapping is allowed to
use the existing saved pipelines.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import re
import uuid

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .config import MODELS_DIR
from .dashboard_utils import MAX_UPLOAD_ROWS, analyze_traffic, required_features
from .predict import load_model
from .preprocessing import build_preprocessor, validate_prediction_columns

MAX_CLASSES = 30
MAX_FEATURES = 500
TARGET_NAMES = {"label", "labels", "attack cat", "attack category", "class", "target",
                "outcome", "intrusion", "is attack", "ground truth"}
IDENTIFIER_NAMES = {"id", "flow id", "flow_id", "timestamp", "time", "record id", "record_id"}
NORMAL_VALUES = {"normal", "benign", "0", "false", "no"}


def normalise(name: str) -> str:
    """Normalise only spelling/punctuation; never infer feature semantics."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", str(name).lower())).strip()


def _lookup(columns: list[str]) -> dict[str, str]:
    return {normalise(column): column for column in columns}


def _first_present(lookup: dict[str, str], candidates: tuple[str, ...]) -> str | None:
    return next((lookup[item] for item in candidates if item in lookup), None)


@dataclass(frozen=True)
class DatasetIdentity:
    name: str
    confidence: str
    evidence: list[str]


def identify_dataset(frame: pd.DataFrame, filename: str = "") -> DatasetIdentity:
    """Identify only from schema evidence, never from a filename."""
    fields = set(_lookup(frame.columns.tolist()))
    profiles = (
        ("UNSW-NB15", {"proto", "service", "state", "attack cat", "label"}),
        ("CICIDS2017/CICIDS2018/CSE-CIC-IDS2018", {"flow duration", "total fwd packets", "protocol", "label"}),
        ("NSL-KDD/KDD-style", {"duration", "protocol type", "service", "flag", "label"}),
        ("ToN-IoT-style", {"proto", "service", "state", "label"}),
        ("BoT-IoT-style", {"proto", "saddr", "daddr", "attack"}),
    )
    matches = [(name, signals & fields) for name, signals in profiles]
    name, evidence = max(matches, key=lambda item: len(item[1]))
    if len(evidence) >= 4:
        return DatasetIdentity(name, "high", sorted(evidence))
    if len(evidence) >= 2:
        return DatasetIdentity(name, "low", sorted(evidence))
    return DatasetIdentity("Custom / unrecognised CSV", "none", [])


def detect_target_column(frame: pd.DataFrame) -> dict[str, Any]:
    lookup = _lookup(frame.columns.tolist())
    exact = _first_present(lookup, tuple(TARGET_NAMES))
    if exact:
        return {"column": exact, "confidence": "high", "reason": "recognised ground-truth label name"}
    candidates = [column for column in frame.columns if "label" in normalise(column) or "target" in normalise(column)]
    if candidates:
        return {"column": candidates[0], "confidence": "low", "reason": "label-like column name; confirm before evaluation"}
    return {"column": None, "confidence": "none", "reason": "no recognised ground-truth label column"}


# Candidate mappings are informative only.  `equivalent` is reserved for an
# exact UNSW feature name, or for the full UNSW schema itself.
EXTERNAL_CANDIDATES = {
    "CICIDS2017/CICIDS2018/CSE-CIC-IDS2018": {
        "dur": (("flow duration",), "Flow Duration is commonly microseconds; UNSW duration units are not verified."),
        "proto": (("protocol",), "Protocol is commonly numeric in CICIDS and is not a verified UNSW category mapping."),
        "spkts": (("total fwd packets",), "Candidate forward-packet count; directional convention must be verified."),
        "dpkts": (("total backward packets", "total bwd packets"), "Candidate reverse-packet count; directional convention must be verified."),
        "sbytes": (("total length of fwd packets",), "Candidate forward-byte count; units/convention must be verified."),
        "dbytes": (("total length of bwd packets",), "Candidate reverse-byte count; units/convention must be verified."),
    },
    "NSL-KDD/KDD-style": {
        "dur": (("duration",), "Candidate duration; verify units against UNSW before use."),
        "proto": (("protocol type",), "Candidate protocol category; taxonomy is not verified against UNSW."),
        "service": (("service",), "Candidate service category; taxonomy is not verified against UNSW."),
        "state": (("flag",), "KDD flag is not automatically equivalent to UNSW state."),
    },
}


def build_feature_mapping(frame: pd.DataFrame, identity: DatasetIdentity) -> dict[str, Any]:
    required = required_features()
    lookup = _lookup(frame.columns.tolist())
    candidates = EXTERNAL_CANDIDATES.get(identity.name, {})
    mapping: dict[str, dict[str, str | None]] = {}
    for target in required:
        exact = lookup.get(normalise(target))
        if exact:
            mapping[target] = {"source": exact, "status": "equivalent", "reason": "exact required feature name"}
            continue
        candidate = candidates.get(target)
        source = _first_present(lookup, candidate[0]) if candidate else None
        if source:
            mapping[target] = {"source": source, "status": "candidate", "reason": candidate[1]}
        else:
            mapping[target] = {"source": None, "status": "missing", "reason": "no semantically verified source feature"}
    equivalent = [target for target, detail in mapping.items() if detail["status"] == "equivalent"]
    candidate_count = sum(detail["status"] == "candidate" for detail in mapping.values())
    compatible = len(equivalent) == len(required)
    return {"required_feature_count": len(required), "equivalent_count": len(equivalent),
            "candidate_count": candidate_count, "missing_count": len(required) - len(equivalent) - candidate_count,
            "pretrained_compatible": compatible, "mapping": mapping,
            "message": "All required UNSW features are present with exact names." if compatible else
                       "Existing UNSW models are blocked: every required feature must be semantically equivalent; candidate mappings are not substituted."}


def dataset_quality_report(frame: pd.DataFrame, target: str | None, filename: str = "") -> dict[str, Any]:
    numeric = frame.select_dtypes(include="number")
    invalid = int(np.isinf(numeric.to_numpy()).sum()) if not numeric.empty else 0
    classes = frame[target].dropna().astype(str).value_counts().to_dict() if target in frame else {}
    synthetic_hint = "synthetic" in filename.lower() or any("synthetic" in normalise(c) or "generated" in normalise(c) for c in frame.columns)
    return {"rows": len(frame), "features": len(frame.columns), "missing_values": int(frame.isna().sum().sum()),
            "duplicate_rows": int(frame.duplicated().sum()), "invalid_numeric_values": invalid,
            "class_distribution": classes, "class_count": len(classes), "synthetic_indicator": synthetic_hint,
            "synthetic_notice": "Synthetic/AI-generated indicator detected; results do not establish real-world detection performance." if synthetic_hint else
                                "No synthetic indicator detected. Dataset origin cannot be proven from CSV contents alone.",
            "distribution_note": "Feature-distribution comparison is only meaningful with an approved matched reference dataset; it is not inferred from column names."}


def inspect_dataset(frame: pd.DataFrame, filename: str = "") -> dict[str, Any]:
    if frame.empty:
        raise ValueError("The uploaded CSV has no data rows.")
    if len(frame) > MAX_UPLOAD_ROWS:
        raise ValueError(f"CSV has {len(frame):,} rows; limit is {MAX_UPLOAD_ROWS:,} rows per analysis.")
    if len(frame.columns) > MAX_FEATURES:
        raise ValueError(f"CSV has {len(frame.columns):,} columns; limit is {MAX_FEATURES:,} columns for local evaluation.")
    identity = identify_dataset(frame, filename)
    target = detect_target_column(frame)
    return {"identity": identity.__dict__, "target": target,
            "quality": dataset_quality_report(frame, target["column"], filename),
            "compatibility": build_feature_mapping(frame, identity)}


def _evaluation_features(frame: pd.DataFrame, target: str) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    exclusions = [column for column in frame.columns if column == target or normalise(column) in IDENTIFIER_NAMES]
    X = frame.drop(columns=exclusions).copy()
    if X.empty:
        raise ValueError("No usable feature columns remain after excluding the target and identifiers.")
    y = frame[target]
    usable = y.notna() & y.astype(str).str.strip().ne("")
    X, y = X.loc[usable].copy(), y.loc[usable].astype(str)
    # Treat a text column as numeric only when virtually every populated value
    # parses as a number. This avoids turning protocol/service names into IDs.
    for column in X.select_dtypes(include="object").columns:
        converted = pd.to_numeric(X[column], errors="coerce")
        populated = X[column].notna().sum()
        if populated and converted.notna().sum() / populated >= .95:
            X[column] = converted
    numeric = X.select_dtypes(include="number").columns
    X[numeric] = X[numeric].replace([np.inf, -np.inf], np.nan)
    if y.nunique() < 2:
        raise ValueError("At least two ground-truth classes are required for supervised evaluation.")
    if y.nunique() > MAX_CLASSES:
        raise ValueError(f"Dataset has {y.nunique()} classes; the local evaluation limit is {MAX_CLASSES}.")
    minimum = int(y.value_counts().min())
    if minimum < 5:
        raise ValueError("Each class needs at least 5 labeled records for stratified train/validation/test evaluation.")
    return X, y, exclusions


def _estimator(name: str):
    choices = {
        "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "random_forest": RandomForestClassifier(n_estimators=150, class_weight="balanced", random_state=42, n_jobs=1),
        "gradient_boosting": GradientBoostingClassifier(random_state=42),
    }
    if name not in choices:
        raise ValueError("Choose Logistic Regression, Random Forest, or Gradient Boosting.")
    return choices[name]


def _positive_class(classes: list[str]) -> str:
    return next((value for value in classes if normalise(value) not in NORMAL_VALUES), classes[-1])


def evaluate_labeled_dataset(frame: pd.DataFrame, target: str, model_name: str = "random_forest",
                             model_dir: Path | None = None) -> dict[str, Any]:
    """Fit a new local model with 60/20/20 stratified splits; never touch UNSW models."""
    X, y, exclusions = _evaluation_features(frame, target)
    X_train_val, X_test, y_train_val, y_test = train_test_split(X, y, test_size=.20, stratify=y, random_state=42)
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_train_val, y_train_val, test_size=.25, stratify=y_train_val, random_state=42)
    pipeline = Pipeline([("preprocessor", build_preprocessor(X_train, scale_numeric=model_name == "logistic_regression")),
                         ("model", _estimator(model_name))])
    pipeline.fit(X_train, y_train)
    predicted = pipeline.predict(X_test)
    classes = sorted(y.unique().tolist())
    binary = len(classes) == 2
    metrics: dict[str, Any] = {"accuracy": float(accuracy_score(y_test, predicted)),
                               "macro_precision": float(precision_score(y_test, predicted, average="macro", zero_division=0)),
                               "macro_recall": float(recall_score(y_test, predicted, average="macro", zero_division=0)),
                               "macro_f1": float(f1_score(y_test, predicted, average="macro", zero_division=0)),
                               "weighted_f1": float(f1_score(y_test, predicted, average="weighted", zero_division=0)),
                               "confusion_matrix": confusion_matrix(y_test, predicted, labels=classes).tolist(),
                               "class_labels": classes,
                               "classification_report": classification_report(y_test, predicted, labels=classes, output_dict=True, zero_division=0)}
    # Keep the simple headline names aligned with the requested evaluation report.
    if binary:
        positive = _positive_class(classes)
        metrics.update({"precision": float(precision_score(y_test, predicted, pos_label=positive, zero_division=0)),
                        "recall": float(recall_score(y_test, predicted, pos_label=positive, zero_division=0)),
                        "f1": float(f1_score(y_test, predicted, pos_label=positive, zero_division=0)),
                        "positive_class": positive})
        matrix = confusion_matrix(y_test, predicted, labels=[next(c for c in classes if c != positive), positive])
        tn, fp, fn, tp = matrix.ravel()
        metrics["false_positive_rate"] = float(fp / (fp + tn)) if fp + tn else None
        metrics["false_negative_rate"] = float(fn / (fn + tp)) if fn + tp else None
        if hasattr(pipeline, "predict_proba"):
            position = list(pipeline.classes_).index(positive)
            metrics["roc_auc"] = float(roc_auc_score((y_test == positive).astype(int), pipeline.predict_proba(X_test)[:, position]))
    else:
        metrics.update({"precision": metrics["macro_precision"], "recall": metrics["macro_recall"], "f1": metrics["macro_f1"]})
    destination = model_dir or MODELS_DIR / "universal"
    destination.mkdir(parents=True, exist_ok=True)
    model_id = str(uuid.uuid4())
    model_path = destination / f"{model_id}.pkl"
    joblib.dump(pipeline, model_path)
    return {"mode": "dataset_specific_supervised_evaluation", "model_name": model_name,
            "model_path": str(model_path), "target_column": target, "excluded_columns": exclusions,
            "feature_count": len(X.columns), "classes": classes,
            "split_sizes": {"training": len(X_train), "validation": len(X_validation), "testing": len(X_test)},
            "metrics": metrics, "test_predictions": pd.DataFrame({"actual": y_test.to_numpy(), "predicted": predicted})}


def predict_with_existing_unsw(frame: pd.DataFrame, compatibility: dict[str, Any]) -> pd.DataFrame:
    if not compatibility.get("pretrained_compatible"):
        raise ValueError("This dataset cannot be sent to the UNSW-NB15 models because the required semantic feature mapping is incomplete.")
    return analyze_traffic(frame)


def score_existing_unsw_predictions(frame: pd.DataFrame, target: str, compatibility: dict[str, Any]) -> dict[str, Any]:
    """Score a fixed saved UNSW binary pipeline against labelled external data.

    This is not a train/test split: the saved model is never fitted on this
    upload.  It is an external-dataset check and is allowed only after strict
    schema compatibility has passed.
    """
    predictions = predict_with_existing_unsw(frame, compatibility)
    actual_source = frame[target]
    usable = actual_source.notna() & actual_source.astype(str).str.strip().ne("")
    if not usable.any():
        raise ValueError("The selected ground-truth column has no usable labels.")
    actual = actual_source.loc[usable].astype(str).map(lambda value: "BENIGN" if normalise(value) in NORMAL_VALUES else "ATTACK")
    predicted = predictions.loc[usable, "binary_predicted_status"].astype(str)
    labels = ["BENIGN", "ATTACK"]
    matrix = confusion_matrix(actual, predicted, labels=labels)
    tn, fp, fn, tp = matrix.ravel()
    metrics = {"accuracy": float(accuracy_score(actual, predicted)),
               "precision": float(precision_score(actual, predicted, pos_label="ATTACK", zero_division=0)),
               "recall": float(recall_score(actual, predicted, pos_label="ATTACK", zero_division=0)),
               "f1": float(f1_score(actual, predicted, pos_label="ATTACK", zero_division=0)),
               "macro_f1": float(f1_score(actual, predicted, average="macro", zero_division=0)),
               "weighted_f1": float(f1_score(actual, predicted, average="weighted", zero_division=0)),
               "false_positive_rate": float(fp / (fp + tn)) if fp + tn else None,
               "false_negative_rate": float(fn / (fn + tp)) if fn + tp else None,
               "confusion_matrix": matrix.tolist(), "class_labels": labels,
               "classification_report": classification_report(actual, predicted, labels=labels, output_dict=True, zero_division=0)}
    model = load_model("binary")
    if hasattr(model, "predict_proba"):
        X = validate_prediction_columns(frame.loc[usable], list(model.feature_names_in_))
        attack_index = list(model.classes_).index(1) if 1 in model.classes_ else 1
        metrics["roc_auc"] = float(roc_auc_score((actual == "ATTACK").astype(int), model.predict_proba(X)[:, attack_index]))
    return {"mode": "existing_unsw_external_evaluation", "model_name": "existing_unsw_binary_gradient_boosting",
            "target_column": target, "split_sizes": {"testing": int(usable.sum())}, "metrics": metrics,
            "test_predictions": predictions}
