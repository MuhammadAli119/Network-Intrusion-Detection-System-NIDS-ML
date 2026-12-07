"""Safe loading and inspection of the official UNSW-NB15 CSV files."""
from pathlib import Path
import pandas as pd
from .config import BINARY_TARGET, TEST_FILE, TRAIN_FILE, UNSW_REQUIRED_COLUMNS

def load_csv(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}. Download the official UNSW-NB15 CSV and place it in data/raw/."
        )
    try:
        data = pd.read_csv(path)
    except (pd.errors.EmptyDataError, UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise ValueError(f"Could not read {path.name}: {exc}") from exc
    if data.empty:
        raise ValueError(f"{path.name} is empty.")
    if BINARY_TARGET not in data.columns:
        raise ValueError(f"{path.name} has no '{BINARY_TARGET}' column; it does not look like an UNSW-NB15 labeled CSV.")
    missing = sorted(set(UNSW_REQUIRED_COLUMNS) - set(data.columns))
    if missing:
        raise ValueError(f"{path.name} is not the expected UNSW-NB15 labeled schema; missing: {', '.join(missing)}")
    return data

def load_training_data() -> pd.DataFrame:
    return load_csv(TRAIN_FILE)

def load_testing_data() -> pd.DataFrame:
    return load_csv(TEST_FILE)

def dataset_summary(data: pd.DataFrame) -> dict:
    """Return inspectable facts without printing or changing the dataframe."""
    return {
        "shape": data.shape,
        "columns": data.columns.tolist(),
        "head": data.head(),
        "missing_values": data.isna().sum()[lambda s: s.gt(0)].sort_values(ascending=False),
        "dtypes": data.dtypes.astype(str),
        "class_distribution": data[BINARY_TARGET].value_counts(dropna=False),
    }

def print_dataset_summary(data: pd.DataFrame, name: str = "Dataset") -> None:
    info = dataset_summary(data)
    print(f"{name} shape: {info['shape']}")
    print("Columns:", ", ".join(info["columns"]))
    print("First five records:\n", info["head"])
    print("Missing values:\n", info["missing_values"] if not info["missing_values"].empty else "None")
    print("Data types:\n", info["dtypes"])
    print("Binary target distribution:\n", info["class_distribution"])
