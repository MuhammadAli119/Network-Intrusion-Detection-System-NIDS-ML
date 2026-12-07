"""K-Means exploration for flows; cluster IDs are never treated as attack labels."""
import joblib
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.metrics import adjusted_rand_score, silhouette_score, davies_bouldin_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .config import KMEANS_MODEL_PATH, ensure_output_directories
from .preprocessing import build_preprocessor, feature_frame

def train_kmeans(data, clusters: int = 3):
    """Fit scalable K-Means to the actual flow features and save the fitted pipeline."""
    # Clustering deliberately excludes targets and categorical label-like fields.
    X = feature_frame(data, "multiclass").select_dtypes(include="number")
    if len(X) > 30000:
        X = X.sample(30000, random_state=42)
    preprocessor = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())])
    transformed = preprocessor.fit_transform(X)
    estimator = KMeans(n_clusters=clusters, n_init=10, random_state=42)
    assignments = estimator.fit_predict(transformed)
    pipeline = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
    ensure_output_directories()
    joblib.dump(pipeline, KMEANS_MODEL_PATH)
    report = {"algorithm": "KMeans", "clusters": clusters, "inertia": float(estimator.inertia_), "features": X.columns.tolist()}
    if "attack_cat" in data:
        report["adjusted_rand_score_vs_attack_categories"] = float(adjusted_rand_score(data.loc[X.index, "attack_cat"], assignments))
    sample_size = min(5000, transformed.shape[0])
    report["silhouette_score_sample"] = float(silhouette_score(transformed[:sample_size], assignments[:sample_size]))
    report["davies_bouldin_score"] = float(davies_bouldin_score(transformed, assignments))
    return pipeline, report

def compare_kmeans(data, cluster_counts=(2, 3, 4, 5)):
    """Run requested k values and persist a true metrics table for notebook use."""
    reports = []
    for clusters in cluster_counts:
        _, report = train_kmeans(data, clusters)
        reports.append(report)
    return pd.DataFrame(reports)
