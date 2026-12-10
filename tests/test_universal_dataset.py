import pandas as pd
import pytest

from src import history_manager
from src.data_loader import load_testing_data
from src.universal_dataset import (detect_target_column, evaluate_labeled_dataset,
                                   identify_dataset, inspect_dataset)


def _binary_frame(rows_per_class=12):
    rows = []
    for label, offset in (("BENIGN", 0), ("ATTACK", 10)):
        for index in range(rows_per_class):
            rows.append({"flow_id": f"{label}-{index}", "duration": float(offset + index),
                         "packets": offset + index + 1, "protocol": "tcp" if index % 2 else "udp", "Label": label})
    return pd.DataFrame(rows)


def test_cicids_schema_is_identified_but_not_unsw_compatible():
    frame = pd.DataFrame({"Flow Duration": [1, 2], "Total Fwd Packets": [2, 3],
                          "Total Backward Packets": [1, 1], "Protocol": [6, 17], "Label": ["BENIGN", "DDoS"]})
    report = inspect_dataset(frame, "anything.csv")
    assert report["identity"]["name"].startswith("CICIDS")
    assert report["compatibility"]["mapping"]["dur"]["status"] == "candidate"
    assert not report["compatibility"]["pretrained_compatible"]


def test_real_unsw_schema_is_compatible_with_saved_pipelines():
    report = inspect_dataset(load_testing_data().head(5), "renamed_external_file.csv")
    assert report["identity"]["name"] == "UNSW-NB15"
    assert report["compatibility"]["pretrained_compatible"]
    assert report["compatibility"]["equivalent_count"] == 42


def test_nsl_kdd_schema_is_identified_but_not_unsw_compatible():
    frame = pd.DataFrame({"duration": [0, 1], "protocol_type": ["tcp", "udp"], "service": ["http", "domain_u"],
                          "flag": ["SF", "S0"], "label": ["normal", "neptune"]})
    report = inspect_dataset(frame)
    assert report["identity"]["name"].startswith("NSL-KDD")
    assert report["compatibility"]["mapping"]["state"]["status"] == "candidate"


def test_custom_and_synthetic_csv_are_reported_without_false_identity():
    frame = pd.DataFrame({"generated_flow": [1, 2], "mystery_value": [3, 4]})
    report = inspect_dataset(frame, "ai_synthetic_flows.csv")
    assert report["identity"]["name"] == "Custom / unrecognised CSV"
    assert report["quality"]["synthetic_indicator"] is True
    assert detect_target_column(frame)["column"] is None


def test_binary_evaluation_excludes_target_and_identifiers(tmp_path):
    result = evaluate_labeled_dataset(_binary_frame(), "Label", "logistic_regression", tmp_path)
    assert result["split_sizes"] == {"training": 14, "validation": 5, "testing": 5}
    assert "Label" in result["excluded_columns"]
    assert "flow_id" in result["excluded_columns"]
    assert 0 <= result["metrics"]["accuracy"] <= 1
    assert "false_positive_rate" in result["metrics"]
    assert "roc_auc" in result["metrics"]
    assert (tmp_path / (result["model_path"].split("\\")[-1] if "\\" in result["model_path"] else result["model_path"].split("/")[-1])).exists()


def test_multiclass_evaluation_has_macro_and_weighted_metrics(tmp_path):
    rows = []
    for label, offset in (("normal", 0), ("scan", 10), ("dos", 20)):
        for index in range(10):
            rows.append({"duration": offset + index, "packets": index + 1, "proto": "tcp", "target": label})
    result = evaluate_labeled_dataset(pd.DataFrame(rows), "target", "random_forest", tmp_path)
    assert len(result["classes"]) == 3
    assert "macro_f1" in result["metrics"]
    assert "weighted_f1" in result["metrics"]
    assert "false_positive_rate" not in result["metrics"]


def test_inspection_rejects_excessive_rows(monkeypatch):
    import src.universal_dataset as universal
    monkeypatch.setattr(universal, "MAX_UPLOAD_ROWS", 2)
    with pytest.raises(ValueError, match="row"):
        inspect_dataset(pd.DataFrame({"x": [1, 2, 3]}))


def test_universal_history_preserves_existing_schema(tmp_path, monkeypatch):
    monkeypatch.setattr(history_manager, "DATA_DIR", tmp_path)
    monkeypatch.setattr(history_manager, "DB_PATH", tmp_path / "history.sqlite3")
    inspection = inspect_dataset(pd.DataFrame({"duration": [1, 2], "label": ["normal", "attack"]}), "custom.csv")
    identifier = history_manager.save_universal_evaluation("custom.csv", inspection, None, "not_run", "blocked", "no labels")
    stored = history_manager.list_universal_evaluations()
    assert stored.iloc[0]["id"] == identifier
    assert stored.iloc[0]["status"] == "blocked"
