"""Central paths and dataset constants. Paths are independent of the CWD."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

TRAIN_FILE = RAW_DATA_DIR / "UNSW_NB15_training-set.csv"
TEST_FILE = RAW_DATA_DIR / "UNSW_NB15_testing-set.csv"
BINARY_TARGET = "label"
MULTICLASS_TARGET = "attack_cat"
# `id` is a dataset row identifier, not a network-flow signal.
IDENTIFIER_COLUMNS = ("id",)
UNSW_REQUIRED_COLUMNS = ("id", "proto", "service", "state", "attack_cat", "label")
MODEL_BINARY_DIR = MODELS_DIR / "binary"
MODEL_MULTICLASS_DIR = MODELS_DIR / "multiclass"
MODEL_CLUSTERING_DIR = MODELS_DIR / "clustering"
BINARY_MODEL_PATH = MODEL_BINARY_DIR / "best_model.pkl"
MULTICLASS_MODEL_PATH = MODEL_MULTICLASS_DIR / "best_model.pkl"
KMEANS_MODEL_PATH = MODELS_DIR / "kmeans_nids_pipeline.joblib"

def ensure_output_directories() -> None:
    for directory in (PROCESSED_DATA_DIR, MODELS_DIR, REPORTS_DIR, FIGURES_DIR, RESULTS_DIR,
                      MODEL_BINARY_DIR, MODEL_MULTICLASS_DIR, MODEL_CLUSTERING_DIR,
                      RESULTS_DIR / "binary", RESULTS_DIR / "multiclass",
                      RESULTS_DIR / "clustering", RESULTS_DIR / "evaluation"):
        directory.mkdir(parents=True, exist_ok=True)
