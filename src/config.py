"""Central paths and dataset constants. Paths are independent of the CWD."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

TRAIN_FILE = RAW_DATA_DIR / "UNSW_NB15_training-set.csv"
TEST_FILE = RAW_DATA_DIR / "UNSW_NB15_testing-set.csv"
BINARY_TARGET = "label"
MULTICLASS_TARGET = "attack_cat"
# `id` is a dataset row identifier, not a network-flow signal.
IDENTIFIER_COLUMNS = ("id",)
UNSW_REQUIRED_COLUMNS = ("id", "proto", "service", "state", "attack_cat", "label")
BINARY_MODEL_PATH = MODELS_DIR / "binary_nids_pipeline.joblib"
MULTICLASS_MODEL_PATH = MODELS_DIR / "multiclass_nids_pipeline.joblib"
KMEANS_MODEL_PATH = MODELS_DIR / "kmeans_nids_pipeline.joblib"

def ensure_output_directories() -> None:
    for directory in (PROCESSED_DATA_DIR, MODELS_DIR, REPORTS_DIR, FIGURES_DIR):
        directory.mkdir(parents=True, exist_ok=True)
