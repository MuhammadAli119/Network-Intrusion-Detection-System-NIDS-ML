import pandas as pd
from src.predict import predict_dataframe
def detect(data: pd.DataFrame) -> pd.DataFrame:
    return predict_dataframe(data, "binary")
