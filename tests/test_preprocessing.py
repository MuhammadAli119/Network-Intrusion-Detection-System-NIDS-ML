import pandas as pd
from src.preprocessing import build_preprocessor, feature_frame
def test_preprocessor_handles_unseen_category():
    train = pd.DataFrame({"proto": ["tcp", "udp"], "dur": [1.0, 2.0], "label": [0, 1]})
    X = feature_frame(train)
    processor = build_preprocessor(X).fit(X)
    assert processor.transform(pd.DataFrame({"proto": ["icmp"], "dur": [3.0]})).shape[0] == 1
def test_targets_not_features():
    data = pd.DataFrame({"id":[1], "label":[1], "attack_cat":["Exploits"], "proto":["tcp"]})
    assert feature_frame(data, "multiclass").columns.tolist() == ["proto"]
    assert feature_frame(data, "binary").columns.tolist() == ["proto"]
