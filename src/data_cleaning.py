"""Conservative cleaning utilities; no target or row is silently discarded."""
from pathlib import Path
import numpy as np
import pandas as pd
from .config import PROCESSED_DATA_DIR, ensure_output_directories

def cleaning_report(data: pd.DataFrame) -> dict:
    numeric = data.select_dtypes(include="number")
    return {
        "rows": len(data),
        "missing_by_column": data.isna().sum()[lambda s: s.gt(0)].to_dict(),
        "duplicate_rows": int(data.duplicated().sum()),
        "infinite_values": int(np.isinf(numeric.to_numpy()).sum()),
    }

def clean_data(data: pd.DataFrame) -> pd.DataFrame:
    """Replace numeric infinities with NA; imputation belongs in the fitted ML pipeline."""
    cleaned = data.copy()
    numeric_columns = cleaned.select_dtypes(include="number").columns
    cleaned[numeric_columns] = cleaned[numeric_columns].replace([np.inf, -np.inf], np.nan)
    # Do not drop duplicates or missing rows: they may be legitimate traffic observations.
    return cleaned

def remove_exact_duplicates(data: pd.DataFrame) -> pd.DataFrame:
    """Optional training-only deduplication. Source CSV files remain unchanged."""
    return data.drop_duplicates().copy()

def save_cleaned_data(data: pd.DataFrame, filename: str) -> Path:
    ensure_output_directories()
    destination = PROCESSED_DATA_DIR / filename
    clean_data(data).to_csv(destination, index=False)
    return destination
