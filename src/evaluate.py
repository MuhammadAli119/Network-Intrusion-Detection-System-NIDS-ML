"""Metrics and charts for fitted classifiers; never fabricates metrics."""
from pathlib import Path
import json
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score,
                             recall_score, roc_auc_score, ConfusionMatrixDisplay)
from .config import FIGURES_DIR, ensure_output_directories

def evaluate_classifier(model, X, y, name: str, output_dir: Path | None = None) -> dict:
    predictions = model.predict(X)
    average = "binary" if len(pd.unique(y)) == 2 else "weighted"
    results = {"accuracy": accuracy_score(y, predictions), "precision": precision_score(y, predictions, average=average, zero_division=0), "recall": recall_score(y, predictions, average=average, zero_division=0), "f1": f1_score(y, predictions, average=average, zero_division=0), "classification_report": classification_report(y, predictions, output_dict=True, zero_division=0)}
    ensure_output_directories()
    out = output_dir or FIGURES_DIR
    out.mkdir(parents=True, exist_ok=True)
    ConfusionMatrixDisplay(confusion_matrix(y, predictions)).plot(xticks_rotation=45)
    plt.tight_layout(); plt.savefig(out / f"{name}_confusion_matrix.png", dpi=150); plt.close()
    if len(pd.unique(y)) == 2 and hasattr(model, "predict_proba"):
        scores = model.predict_proba(X)[:, 1]
        results["roc_auc"] = roc_auc_score(y, scores)
        precision, recall, _ = precision_recall_curve(y, scores)
        plt.plot(recall, precision); plt.xlabel("Recall"); plt.ylabel("Precision"); plt.title("Precision–Recall curve")
        plt.tight_layout(); plt.savefig(out / f"{name}_precision_recall.png", dpi=150); plt.close()
    return results

def save_report(results: dict, path: Path) -> None:
    path.write_text(json.dumps(results, indent=2, default=float), encoding="utf-8")
