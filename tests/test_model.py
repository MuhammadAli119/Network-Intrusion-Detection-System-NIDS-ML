from src.train import candidate_models
def test_binary_model_candidates_present():
    assert {"logistic_regression", "decision_tree", "random_forest", "knn", "svm", "gradient_boosting"} <= set(candidate_models())
