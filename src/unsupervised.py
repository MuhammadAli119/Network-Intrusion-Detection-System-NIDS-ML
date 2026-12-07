"""K-Means exploration for flows; cluster IDs are never treated as attack labels."""
import joblib
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.pipeline import Pipeline
from .config import KMEANS_MODEL_PATH, ensure_output_directories
from .preprocessing import build_preprocessor, feature_frame

def train_kmeans(data, clusters: int = 10):
    """Fit scalable K-Means to the actual flow features and save the fitted pipeline."""
    X = feature_frame(data, "multiclass")
    preprocessor = build_preprocessor(X)
    transformed = preprocessor.fit_transform(X)
    estimator = MiniBatchKMeans(n_clusters=clusters, batch_size=4096, n_init=10, random_state=42)
    assignments = estimator.fit_predict(transformed)
    pipeline = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
    ensure_output_directories()
    joblib.dump(pipeline, KMEANS_MODEL_PATH)
    report = {"algorithm": "MiniBatchKMeans", "clusters": clusters, "inertia": float(estimator.inertia_)}
    if "attack_cat" in data:
        report["adjusted_rand_score_vs_attack_categories"] = float(adjusted_rand_score(data["attack_cat"], assignments))
    sample_size = min(5000, transformed.shape[0])
    report["silhouette_score_sample"] = float(silhouette_score(transformed[:sample_size], assignments[:sample_size]))
    return pipeline, report
