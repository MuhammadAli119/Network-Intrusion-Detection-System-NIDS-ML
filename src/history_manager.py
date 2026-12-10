"""SQLite storage for privacy-conscious CSV analysis summaries and prediction reports."""
from __future__ import annotations
import json, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from .config import DATA_DIR

DB_PATH = DATA_DIR / "nids_history.sqlite3"
REPORT_DIR = DATA_DIR / "history_reports"

def _connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH); conn.execute("""CREATE TABLE IF NOT EXISTS analyses (
        id TEXT PRIMARY KEY, analyzed_at TEXT NOT NULL, filename TEXT NOT NULL, total_records INTEGER NOT NULL,
        benign_count INTEGER NOT NULL, attack_count INTEGER NOT NULL, categories_json TEXT NOT NULL, report_path TEXT NOT NULL)""")
    # A separate table preserves the original analysis schema and its existing rows.
    conn.execute("""CREATE TABLE IF NOT EXISTS universal_evaluations (
        id TEXT PRIMARY KEY, evaluated_at TEXT NOT NULL, filename TEXT NOT NULL, dataset_identification TEXT NOT NULL,
        evaluation_mode TEXT NOT NULL, model_used TEXT NOT NULL, mapping_json TEXT NOT NULL,
        training_rows INTEGER, validation_rows INTEGER, testing_rows INTEGER, metrics_json TEXT NOT NULL,
        status TEXT NOT NULL, synthetic_indicator INTEGER NOT NULL)""")
    return conn

def save_analysis(filename: str, predictions: pd.DataFrame, summary: dict) -> str:
    """Stores only derived predictions, never the uploaded feature values."""
    identifier = str(uuid.uuid4()); analyzed_at = datetime.now(timezone.utc).isoformat(); REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / f"{identifier}.csv"
    predictions[["record_number", "binary_predicted_status", "predicted_attack_category", "detection_result"]].to_csv(report_path, index=False)
    with _connection() as conn:
        conn.execute("INSERT INTO analyses VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (identifier, analyzed_at, Path(filename).name, summary["total"], summary["benign"], summary["attack"], json.dumps(summary["categories"]), str(report_path)))
    return identifier

def list_analyses() -> pd.DataFrame:
    with _connection() as conn: data = pd.read_sql_query("SELECT id, analyzed_at, filename, total_records, benign_count, attack_count, categories_json, report_path FROM analyses ORDER BY analyzed_at DESC", conn)
    if not data.empty: data["predicted_categories"] = data.pop("categories_json").map(lambda v: ", ".join(json.loads(v).keys()) or "None")
    return data

def report_bytes(identifier: str) -> bytes:
    with _connection() as conn: row = conn.execute("SELECT report_path FROM analyses WHERE id = ?", (identifier,)).fetchone()
    if not row: raise ValueError("Unknown analysis history record.")
    return Path(row[0]).read_bytes()

def save_universal_evaluation(filename: str, inspection: dict, outcome: dict | None,
                              mode: str, status: str, error: str | None = None) -> str:
    """Persist metadata/metrics only; raw uploads and prediction rows are not stored."""
    identifier = str(uuid.uuid4()); evaluated_at = datetime.now(timezone.utc).isoformat()
    split = (outcome or {}).get("split_sizes", {})
    metrics = (outcome or {}).get("metrics", {})
    if error:
        metrics = {"error": error}
    with _connection() as conn:
        conn.execute("INSERT INTO universal_evaluations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            identifier, evaluated_at, Path(filename).name, json.dumps(inspection["identity"]), mode,
            (outcome or {}).get("model_name", "existing_unsw_pipelines" if mode == "existing_unsw_prediction" else "not_run"),
            json.dumps(inspection["compatibility"]), split.get("training"), split.get("validation"), split.get("testing"),
            json.dumps(metrics), status, int(bool(inspection["quality"].get("synthetic_indicator"))),
        ))
    return identifier

def list_universal_evaluations() -> pd.DataFrame:
    with _connection() as conn:
        data = pd.read_sql_query("SELECT * FROM universal_evaluations ORDER BY evaluated_at DESC", conn)
    if not data.empty:
        data["dataset_type"] = data["dataset_identification"].map(lambda value: json.loads(value).get("name", "Unknown"))
        data["accuracy"] = data["metrics_json"].map(lambda value: json.loads(value).get("accuracy"))
    return data
