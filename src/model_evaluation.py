"""Metrics, plots, and model-comparison utilities. Results are always computed."""
from __future__ import annotations
from pathlib import Path
import time
import matplotlib
matplotlib.use("Agg")  # Supports headless execution (CI/servers) without Tk.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score, ConfusionMatrixDisplay)

def evaluate_predictions(y_true, predictions, task: str) -> dict:
    if task == "binary":
        average, positive = "binary", 1
        metrics = {"accuracy": accuracy_score(y_true, predictions),
                   "precision": precision_score(y_true, predictions, average=average, pos_label=positive, zero_division=0),
                   "recall": recall_score(y_true, predictions, average=average, pos_label=positive, zero_division=0),
                   "f1": f1_score(y_true, predictions, average=average, pos_label=positive, zero_division=0)}
    else:
        metrics = {"accuracy": accuracy_score(y_true, predictions)}
        for average in ("macro", "weighted"):
            for metric, fn in (("precision", precision_score), ("recall", recall_score), ("f1", f1_score)):
                metrics[f"{average}_{metric}"] = fn(y_true, predictions, average=average, zero_division=0)
        metrics.update({"precision": metrics["macro_precision"], "recall": metrics["macro_recall"], "f1": metrics["macro_f1"]})
    metrics["classification_report"] = classification_report(y_true, predictions, output_dict=True, zero_division=0)
    metrics["confusion_matrix"] = confusion_matrix(y_true, predictions).tolist()
    return metrics

def predict_safely(model, X, batch_size: int = 1000):
    """Bound peak memory for distance-based predictors on a large validation split."""
    if model.named_steps["model"].__class__.__name__ not in {"KNeighborsClassifier", "SVC"} or len(X) <= batch_size:
        return model.predict(X)
    return np.concatenate([model.predict(X.iloc[start:start + batch_size]) for start in range(0, len(X), batch_size)])

def evaluate_model(model, X, y, task: str) -> dict:
    started = time.perf_counter(); predictions = predict_safely(model, X)
    result = evaluate_predictions(y, predictions, task)
    result["prediction_seconds"] = time.perf_counter() - started
    return result

def save_confusion_matrix(y, predictions, title: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 6))
    ConfusionMatrixDisplay.from_predictions(y, predictions, xticks_rotation=45, ax=ax, colorbar=False)
    ax.set_title(title); fig.tight_layout(); path.parent.mkdir(parents=True, exist_ok=True); fig.savefig(path, dpi=150); plt.close(fig)

def save_comparison_charts(table: pd.DataFrame, output_dir: Path, prefix: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    columns = [c for c in ("accuracy", "precision", "recall", "f1") if c in table]
    for metric in columns:
        ax = table.plot.bar(x="model", y=metric, legend=False, ylim=(0, 1), title=f"{prefix}: {metric}")
        ax.set_ylabel(metric); ax.figure.tight_layout(); ax.figure.savefig(output_dir / f"{prefix}_{metric}.png", dpi=150); plt.close(ax.figure)

def training_validation_gap(train_metrics: dict, validation_metrics: dict) -> dict:
    gap = train_metrics["f1"] - validation_metrics["f1"]
    finding = "no strong evidence of overfitting"
    if gap >= .10: finding = "possible overfitting: training F1 exceeds validation F1 by at least 0.10"
    elif train_metrics["f1"] < .60 and validation_metrics["f1"] < .60: finding = "possible underfitting: both training and validation F1 are low"
    return {"train_f1": train_metrics["f1"], "validation_f1": validation_metrics["f1"], "f1_gap": gap, "interpretation": finding}
