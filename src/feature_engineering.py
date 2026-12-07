"""Small, explicit feature-engineering helpers for experiments."""
import numpy as np
import pandas as pd

def add_log_duration(data: pd.DataFrame) -> pd.DataFrame:
    """Optional, non-destructive transform. Use only after validating it improves validation results."""
    result = data.copy()
    if "dur" in result.columns:
        durations = pd.to_numeric(result["dur"], errors="coerce").clip(lower=0)
        result["log_dur"] = np.log1p(durations)
    return result
