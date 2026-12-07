"""Read-only dashboard helpers: validation, two-stage inference, and Plotly views."""
from __future__ import annotations
import json
from pathlib import Path
import joblib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from .config import PROJECT_ROOT, RESULTS_DIR, REPORTS_DIR
from .preprocessing import validate_prediction_columns
from .predict import predict_dataframe

MAX_UPLOAD_BYTES = 100 * 1024 * 1024
MAX_UPLOAD_ROWS = 250_000
NORMAL_CATEGORIES = {"normal", "benign"}
COLORS = {"BENIGN": "#22c55e", "ATTACK": "#ef4444", "INCONSISTENT": "#f59e0b"}

def soc_figure(fig):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#121F33", plot_bgcolor="#121F33",
        font={"color": "#F1F5F9", "size": 13},
        title={"font": {"color": "#F1F5F9", "size": 17}, "x": 0.02, "xanchor": "left", "y": 0.97},
        margin={"l": 24, "r": 24, "t": 72, "b": 52}, legend_title_text="",
        legend={"font": {"color": "#F1F5F9"}, "bgcolor": "rgba(0,0,0,0)"},
        hoverlabel={"bgcolor": "#182840", "font": {"color": "#F1F5F9", "size": 13}},
        height=350,
    )
    fig.update_xaxes(automargin=True, gridcolor="#334155", zerolinecolor="#334155",
                     tickfont={"color": "#CBD5E1", "size": 12}, title_font={"color": "#CBD5E1", "size": 13})
    fig.update_yaxes(automargin=True, gridcolor="#334155", zerolinecolor="#334155",
                     tickfont={"color": "#CBD5E1", "size": 12}, title_font={"color": "#CBD5E1", "size": 13})
    fig.update_traces(textfont={"color": "#F1F5F9"})
    return fig

def model_path(task: str) -> Path:
    return PROJECT_ROOT / "models" / task / "best_model.pkl"

def load_dashboard_model(task: str):
    path = model_path(task)
    if not path.exists(): raise FileNotFoundError(f"Saved {task} model is unavailable: {path}")
    return joblib.load(path)

def required_features() -> list[str]:
    return list(load_dashboard_model("binary").feature_names_in_)

def validate_upload(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty: raise ValueError("The uploaded CSV has no data rows.")
    if len(frame) > MAX_UPLOAD_ROWS: raise ValueError(f"CSV has {len(frame):,} rows; limit is {MAX_UPLOAD_ROWS:,} rows per analysis.")
    return validate_prediction_columns(frame, required_features())

def analyze_traffic(frame: pd.DataFrame) -> pd.DataFrame:
    """Two-stage inference. Raw records never enter history storage."""
    X = validate_upload(frame)
    # Reuse the application's established prediction API; its pipeline owns preprocessing.
    binary = predict_dataframe(frame, "binary")["prediction"]
    status = binary.map({"Benign": "BENIGN", "Attack": "ATTACK"}).fillna(binary.astype(str).str.upper())
    result = pd.DataFrame({"record_number": range(1, len(frame) + 1), "binary_predicted_status": status.to_numpy(),
                           "predicted_attack_category": pd.NA, "detection_result": pd.NA})
    attacks = status.eq("ATTACK")
    result.loc[~attacks, "predicted_attack_category"] = "Normal Traffic"
    result.loc[~attacks, "detection_result"] = "Normal Traffic"
    if attacks.any():
        multiclass = predict_dataframe(frame.loc[attacks], "multiclass")["attack_category_prediction"]
        categories = pd.Series(multiclass.to_numpy(), index=result.index[attacks]).astype(str)
        result.loc[attacks, "predicted_attack_category"] = categories
        inconsistent = categories.str.strip().str.lower().isin(NORMAL_CATEGORIES)
        result.loc[attacks, "detection_result"] = "Attack category predicted"
        result.loc[categories.index[inconsistent], "detection_result"] = "Inconsistent: binary ATTACK, multiclass normal"
    # Uploaded labels remain optional reference fields and are never model inputs.
    for label in ("label", "attack_cat"):
        if label in frame: result[f"actual_{label}"] = frame[label].to_numpy()
    return result

def summary(predictions: pd.DataFrame) -> dict:
    attacks = predictions["binary_predicted_status"].eq("ATTACK")
    total, attack_count = len(predictions), int(attacks.sum())
    return {"total": total, "benign": total - attack_count, "attack": attack_count,
            "benign_pct": (total - attack_count) / total * 100 if total else 0,
            "attack_pct": attack_count / total * 100 if total else 0,
            "categories": predictions.loc[attacks, "predicted_attack_category"].value_counts().to_dict()}

def distribution_chart(predictions: pd.DataFrame):
    counts = predictions["binary_predicted_status"].value_counts().rename_axis("status").reset_index(name="records")
    return soc_figure(px.pie(counts, names="status", values="records", color="status", color_discrete_map=COLORS, hole=.62, title="Traffic distribution"))

def category_chart(predictions: pd.DataFrame):
    counts = predictions.loc[predictions.binary_predicted_status.eq("ATTACK"), "predicted_attack_category"].value_counts().rename_axis("category").reset_index(name="records")
    if counts.empty:
        return soc_figure(go.Figure()).update_layout(title="Attack category distribution", annotations=[{"text": "No predicted attacks in this analysis", "showarrow": False, "font": {"color": "#94A3B8", "size": 16}}])
    counts = counts.sort_values("records")
    return soc_figure(px.bar(counts, x="records", y="category", orientation="h", color="category", title="Attack category distribution", text_auto=True, hover_data={"records": ":,"})).update_layout(showlegend=False, yaxis_title="", xaxis_title="Records")

def performance_chart(table: pd.DataFrame, title: str):
    columns = [c for c in ("accuracy", "precision", "recall", "f1") if c in table]
    melted = table.melt(id_vars="model", value_vars=columns, var_name="metric", value_name="score")
    return soc_figure(px.bar(melted, x="model", y="score", color="metric", barmode="group", title=title, range_y=[0, 1]))

def load_comparison(task: str) -> pd.DataFrame:
    path = RESULTS_DIR / task / "model_comparison.csv"
    if not path.exists(): raise FileNotFoundError(f"No saved {task} comparison found.")
    return pd.read_csv(path)

def load_report(task: str) -> dict:
    path = REPORTS_DIR / f"official_{task}_evaluation.json"
    if not path.exists(): return {}
    return json.loads(path.read_text(encoding="utf-8"))

def load_baseline_summary() -> dict:
    """Return saved training-dataset counts; never infer them from model metrics."""
    path = RESULTS_DIR / "binary" / "training_metadata.json"
    if not path.exists(): return {}
    counts = json.loads(path.read_text(encoding="utf-8")).get("class_distribution", {})
    benign, attack = int(counts.get("0", 0)), int(counts.get("1", 0))
    total = benign + attack
    categories = {}
    multi_path = RESULTS_DIR / "multiclass" / "training_metadata.json"
    if multi_path.exists():
        categories = {str(k): int(v) for k, v in json.loads(multi_path.read_text(encoding="utf-8")).get("class_distribution", {}).items() if str(k).strip().lower() not in NORMAL_CATEGORIES}
    return {"total": total, "benign": benign, "attack": attack, "benign_pct": benign / total * 100 if total else 0, "attack_pct": attack / total * 100 if total else 0, "categories": categories}

def baseline_distribution_chart(stats: dict):
    data = pd.DataFrame({"status": ["BENIGN", "ATTACK"], "records": [stats["benign"], stats["attack"]]})
    return soc_figure(px.pie(data, names="status", values="records", color="status", color_discrete_map=COLORS, hole=.62, title="Training traffic distribution"))

def baseline_category_chart(stats: dict):
    counts = pd.Series(stats.get("categories", {}), name="records").rename_axis("category").reset_index().sort_values("records")
    return soc_figure(px.bar(counts, x="records", y="category", orientation="h", color="category", title="Training attack category distribution", text_auto=True, hover_data={"records": ":,"})).update_layout(showlegend=False, yaxis_title="", xaxis_title="Records")
