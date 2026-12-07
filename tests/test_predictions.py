import pandas as pd
import pytest
from src.preprocessing import validate_prediction_columns
def test_invalid_upload_columns_are_rejected():
    with pytest.raises(ValueError, match="missing required"):
        validate_prediction_columns(pd.DataFrame({"dur": [1]}), ["dur", "proto"])
