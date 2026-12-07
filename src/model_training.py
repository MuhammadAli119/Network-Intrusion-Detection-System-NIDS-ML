"""Leak-free supervised model development against the official UNSW training file."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import time
import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from .config import (BINARY_TARGET, MULTICLASS_TARGET, MODEL_BINARY_DIR, MODEL_MULTICLASS_DIR,
                     RESULTS_DIR, ensure_output_directories)
from .data_loader import load_training_data
from .model_evaluation import evaluate_model, predict_safely, save_comparison_charts, save_confusion_matrix, training_validation_gap
from .model_utils import write_json
from .preprocessing import build_preprocessor, feature_audit, feature_frame

RANDOM_STATE = 42
SLOW_MODEL_MAX_ROWS = 20000

def candidate_models() -> dict:
    return {
        "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "decision_tree": DecisionTreeClassifier(max_depth=20, min_samples_split=5, class_weight="balanced", random_state=RANDOM_STATE),
        "random_forest": RandomForestClassifier(n_estimators=80, max_depth=16, min_samples_split=5, class_weight="balanced", random_state=RANDOM_STATE, n_jobs=1),
        "knn": KNeighborsClassifier(n_neighbors=7, n_jobs=1),
        "svm": SVC(C=2.0, class_weight="balanced", kernel="rbf", cache_size=1000, random_state=RANDOM_STATE),
        "gradient_boosting": GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=RANDOM_STATE),
    }

def _stratified_cap(X, y, max_rows: int):
    if len(X) <= max_rows: return X, y, None
    chosen, _, chosen_y, _ = train_test_split(X, y, train_size=max_rows, stratify=y, random_state=RANDOM_STATE)
    return chosen, chosen_y, max_rows

def _pipeline(X_train: pd.DataFrame, name: str, estimator) -> Pipeline:
    # Tree models retain raw numeric magnitudes; distance/margin models get scaling.
    return Pipeline([("preprocessor", build_preprocessor(X_train, scale_numeric=name not in {"decision_tree", "random_forest", "gradient_boosting"})), ("model", estimator)])

def train_task(task: str = "binary", tune: bool = False) -> dict:
    if task not in {"binary", "multiclass"}: raise ValueError("task must be 'binary' or 'multiclass'")
    data = load_training_data(); target = BINARY_TARGET if task == "binary" else MULTICLASS_TARGET
    data = data.dropna(subset=[target]).copy(); data = data[data[target].astype(str).str.strip().ne("")]
    X, y = feature_frame(data, task), data[target]
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=.2, random_state=RANDOM_STATE, stratify=y)
    ensure_output_directories(); model_dir = MODEL_BINARY_DIR if task == "binary" else MODEL_MULTICLASS_DIR
    result_dir = RESULTS_DIR / task; rows=[]; diagnostics={}
    for name, estimator in candidate_models().items():
        # Nonlinear models use a reproducible stratified cap: practical on a laptop,
        # while validation stays the complete 20% official-development holdout.
        # Multinomial solvers also expand work by class; cap all multiclass fits.
        all_cap = 10000 if task == "multiclass" else None
        slow_cap = 5000 if task == "multiclass" else SLOW_MODEL_MAX_ROWS
        caps = {"random_forest": slow_cap, "gradient_boosting": slow_cap,
                "svm": 3000, "knn": 3000}
        cap_rows = caps.get(name, all_cap)
        fit_X, fit_y, cap = _stratified_cap(X_train, y_train, cap_rows) if cap_rows else (X_train, y_train, None)
        pipeline = _pipeline(fit_X, name, estimator); started = time.perf_counter(); pipeline.fit(fit_X, fit_y); fit_seconds = time.perf_counter()-started
        validation = evaluate_model(pipeline, X_val, y_val, task); train_metrics = evaluate_model(pipeline, fit_X, fit_y, task)
        record = {"model": name, "training_seconds": fit_seconds, "training_rows": len(fit_X), "row_cap_applied": cap is not None,
                  **{k:v for k,v in validation.items() if k not in {"classification_report", "confusion_matrix"}}}
        rows.append(record); diagnostics[name] = {"validation": validation, "training": train_metrics, "generalization": training_validation_gap(train_metrics, validation)}
        joblib.dump(pipeline, model_dir / f"{name}.pkl")
        save_confusion_matrix(y_val, predict_safely(pipeline, X_val), f"{task}: {name} validation", result_dir / f"{name}_confusion_matrix.png")
    table = pd.DataFrame(rows).sort_values(["recall", "f1", "precision"], ascending=False)
    # Detection recall is primary, then F1/precision break ties; official test remains unused.
    best_name = table.iloc[0]["model"]; best = joblib.load(model_dir / f"{best_name}.pkl"); joblib.dump(best, model_dir / "best_model.pkl")
    table.to_csv(result_dir / "model_comparison.csv", index=False); save_comparison_charts(table, result_dir, f"{task}_validation")
    metadata = {"task": task, "selection_rule": "highest validation recall, then F1 and precision", "best_model": best_name,
                "feature_columns": X.columns.tolist(), "classes": sorted(map(str, y.unique())), "class_distribution": y.value_counts().to_dict(),
                "data_audit": feature_audit(data), "models": diagnostics, "comparison": rows}
    write_json(result_dir / "training_metadata.json", metadata); write_json(model_dir / "metadata.json", metadata)
    if tune: _tune_random_forest(task, X_train, y_train, model_dir)
    return metadata

def _tune_random_forest(task, X_train, y_train, model_dir):
    """Small optional training-only search; never reads the official test set."""
    pipe = _pipeline(X_train, "random_forest", candidate_models()["random_forest"])
    scoring = "recall" if task == "binary" else "f1_macro"
    search = RandomizedSearchCV(pipe, {"model__max_depth":[12,20,None], "model__min_samples_split":[2,5,10], "model__n_estimators":[100,200]},
                                n_iter=4, scoring=scoring, cv=StratifiedKFold(3, shuffle=True, random_state=RANDOM_STATE), n_jobs=-1, random_state=RANDOM_STATE)
    search.fit(X_train, y_train); joblib.dump(search.best_estimator_, model_dir / "random_forest_tuned.pkl")
    write_json(model_dir / "tuning.json", {"best_params": search.best_params_, "best_cv_score": search.best_score_, "scoring": scoring})

def train_all(tune: bool = False) -> dict:
    return {"binary": train_task("binary", tune), "multiclass": train_task("multiclass", tune)}
