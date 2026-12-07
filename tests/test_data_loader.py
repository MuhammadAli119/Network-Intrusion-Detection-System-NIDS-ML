import pandas as pd
import pytest
from src.data_loader import load_csv, dataset_summary, load_testing_data, load_training_data
def test_missing_file_has_actionable_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="Download"):
        load_csv(tmp_path / "missing.csv")
def test_summary_includes_label_distribution():
    data = pd.DataFrame({"label": [0, 1], "dur": [1, 2]})
    assert dataset_summary(data)["class_distribution"].to_dict() == {0: 1, 1: 1}

def test_actual_unsw_files_load_with_matching_schema():
    train, test = load_training_data(), load_testing_data()
    assert train.shape == (175341, 45)
    assert test.shape == (82332, 45)
    assert train.columns.tolist() == test.columns.tolist()
