"""Training entry points. Validation selects models; official test data remains untouched."""
from __future__ import annotations
import json
import joblib
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from .config import (BINARY_MODEL_PATH, BINARY_TARGET, MODELS_DIR, MULTICLASS_MODEL_PATH,
                     MULTICLASS_TARGET, ensure_output_directories)
from .data_loader import load_training_data
from .preprocessing import build_preprocessor, feature_frame

def candidate_models(multiclass: bool = False) -> dict:
    # SVC probability is enabled to support dashboard confidence, at a training-time cost.
    return {
        "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "decision_tree": DecisionTreeClassifier(class_weight="balanced", random_state=42),
        "random_forest": RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1),
        "knn": KNeighborsClassifier(),
        "svm": SVC(class_weight="balanced", probability=True, random_state=42),
        "gradient_boosting": GradientBoostingClassifier(random_state=42),
    }

def train_task(task: str = "binary") -> tuple[Pipeline, dict]:
    data = load_training_data()
    target = BINARY_TARGET if task == "binary" else MULTICLASS_TARGET
    if target not in data:
        raise ValueError(f"Training data has no '{target}' column.")
    # Empty attack categories cannot define a multiclass class, so only these rows are excluded.
    if task == "multiclass":
        data = data.dropna(subset=[target]).copy()
        data = data[data[target].astype(str).str.strip().ne("")]
    X, y = feature_frame(data, task), data[target]
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    scores, best_name, best_pipeline, best_score = {}, None, None, -1.0
    for name, estimator in candidate_models(task == "multiclass").items():
        pipeline = Pipeline([("preprocessor", build_preprocessor(X_train)), ("model", estimator)])
        pipeline.fit(X_train, y_train)
        score = float(pipeline.score(X_val, y_val))
        scores[name] = score
        if score > best_score:
            best_name, best_pipeline, best_score = name, pipeline, score
    ensure_output_directories()
    model_path = BINARY_MODEL_PATH if task == "binary" else MULTICLASS_MODEL_PATH
    joblib.dump(best_pipeline, model_path)
    metadata = {"task": task, "best_model": best_name, "validation_accuracy": best_score,
                "candidate_validation_accuracy": scores, "feature_columns": X.columns.tolist()}
    model_path.with_suffix(".json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return best_pipeline, metadata

def train_all() -> dict:
    _, binary = train_task("binary")
    results = {"binary": binary}
    try:
        _, results["multiclass"] = train_task("multiclass")
    except ValueError as error:
        results["multiclass"] = {"skipped": str(error)}
    return results
