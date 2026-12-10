"""Local, conservative evaluation page for datasets beyond UNSW-NB15."""
from pathlib import Path
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.dashboard_utils import MAX_UPLOAD_BYTES, soc_figure
from src.history_manager import list_universal_evaluations, save_universal_evaluation
from src.universal_dataset import (evaluate_labeled_dataset, inspect_dataset, predict_with_existing_unsw,
                                   score_existing_unsw_predictions)
from src.dashboard_ui import apply_theme, info_banner, metric_card, page_header, section, sidebar_brand

apply_theme()
sidebar_brand()
page_header("UNIVERSAL EVALUATION", "Universal Dataset Evaluation",
            "Inspect schemas first. Existing UNSW models run only on complete, semantically compatible feature schemas.")
info_banner("All processing is local. A recognised dataset name does not imply compatibility with the saved UNSW-NB15 models.")

upload = st.file_uploader("Upload network intrusion dataset CSV", type="csv", key="universal_dataset")
if upload:
    try:
        if upload.size > MAX_UPLOAD_BYTES:
            raise ValueError("CSV exceeds the 100 MB limit.")
        frame = pd.read_csv(upload)
        inspection = inspect_dataset(frame, upload.name)
        identity, target, quality, compatibility = (inspection[key] for key in ("identity", "target", "quality", "compatibility"))

        section("Dataset identification", "SCHEMA-BASED")
        columns = st.columns(4)
        metric_card(columns[0], "Dataset type", identity["name"], f"Schema confidence: {identity['confidence']}", "cyan")
        metric_card(columns[1], "Records", f"{quality['rows']:,}", f"{quality['features']:,} uploaded columns", "cyan")
        metric_card(columns[2], "Ground truth", target["column"] or "Not found", target["reason"], "green" if target["column"] else "orange")
        metric_card(columns[3], "Compatibility", "READY" if compatibility["pretrained_compatible"] else "NOT READY",
                    "Existing UNSW pipelines" if compatibility["pretrained_compatible"] else "Separate evaluation required", "green" if compatibility["pretrained_compatible"] else "orange")
        if identity["evidence"]:
            st.caption("Identification evidence: " + ", ".join(identity["evidence"]))
        st.warning(quality["synthetic_notice"])

        section("Data quality and compatibility report", "NO SILENT SUBSTITUTION")
        left, right = st.columns(2)
        left.json({key: quality[key] for key in ("missing_values", "duplicate_rows", "invalid_numeric_values", "class_count", "class_distribution", "distribution_note")})
        right.json({key: compatibility[key] for key in ("required_feature_count", "equivalent_count", "candidate_count", "missing_count", "pretrained_compatible", "message")})
        mapping_table = pd.DataFrame([
            {"required_unsw_feature": required, **detail}
            for required, detail in compatibility["mapping"].items()
        ])
        show_all = st.checkbox("Show all required UNSW feature mappings", value=False)
        st.dataframe(mapping_table if show_all else mapping_table[mapping_table.status.ne("missing")],
                     use_container_width=True, hide_index=True)

        target_options = ["No ground-truth label"] + frame.columns.tolist()
        detected = target["column"]
        index = target_options.index(detected) if detected in target_options else 0
        selected_target = st.selectbox("Ground-truth label column", target_options, index=index,
                                       help="Choose only a column that contains the actual class for each record. It will never be used as a model input.")
        has_labels = selected_target != "No ground-truth label"
        modes = []
        if compatibility["pretrained_compatible"]:
            modes.append("Existing UNSW model prediction")
        if has_labels:
            modes.append("Dataset-specific supervised evaluation")
        if not modes:
            st.info("No safe evaluation mode is available: labels are required to train a dataset-specific model, and the saved UNSW models require a complete equivalent mapping.")
        else:
            mode = st.radio("Evaluation mode", modes, help="Prediction mode does not retrain or overwrite saved UNSW models.")
            model_name = None
            if mode == "Dataset-specific supervised evaluation":
                model_name = st.selectbox("Model selection", ["random_forest", "logistic_regression", "gradient_boosting"],
                                           format_func=lambda value: value.replace("_", " ").title())
                if target["confidence"] == "low" and selected_target == target["column"]:
                    st.info("The label was detected from a label-like name with low confidence. Confirm it is ground truth before running.")
                st.caption("Uses stratified 60% training, 20% validation, and 20% untouched test records. Identifiers and the selected target are excluded.")
            else:
                st.caption("Runs the saved UNSW pipelines with their original fitted preprocessing. If you select a ground-truth column, it also reports external binary metrics without retraining the model.")
            if st.button("Run evaluation", type="primary"):
                with st.spinner("Processing locally; no raw upload is retained..."):
                    if mode == "Existing UNSW model prediction":
                        if has_labels:
                            outcome = score_existing_unsw_predictions(frame, selected_target, compatibility)
                        else:
                            predictions = predict_with_existing_unsw(frame, compatibility)
                            outcome = {"mode": "existing_unsw_prediction", "model_name": "existing_unsw_pipelines",
                                       "split_sizes": {}, "metrics": {}, "test_predictions": predictions}
                    else:
                        outcome = evaluate_labeled_dataset(frame, selected_target, model_name)
                    save_universal_evaluation(upload.name, inspection, outcome, outcome["mode"], "completed")
                st.session_state["universal_outcome"] = outcome
                st.success("Evaluation complete. Metadata and metrics were saved to local evaluation history.")

        outcome = st.session_state.get("universal_outcome")
        if outcome:
            section("Evaluation results", "LOCAL RESULT")
            if outcome["mode"] == "existing_unsw_prediction":
                prediction_frame = outcome["test_predictions"]
                st.dataframe(prediction_frame.head(100), use_container_width=True)
                st.download_button("Download prediction report", prediction_frame.to_csv(index=False).encode(),
                                   "universal_unsw_predictions.csv", "text/csv")
            else:
                metrics = outcome["metrics"]
                result_cards = st.columns(4)
                metric_card(result_cards[0], "Model", outcome["model_name"].replace("_", " ").title(), "Dataset-specific saved model", "cyan")
                metric_card(result_cards[1], "Test accuracy", f"{metrics['accuracy']:.1%}", f"{outcome['split_sizes']['testing']:,} held-out records", "green")
                metric_card(result_cards[2], "F1 score", f"{metrics['f1']:.1%}", "Macro F1 for multiclass", "orange")
                metric_card(result_cards[3], "Weighted F1", f"{metrics['weighted_f1']:.1%}", "Class-frequency weighted", "cyan")
                st.json({key: value for key, value in metrics.items() if key not in {"classification_report", "confusion_matrix", "class_labels"}})
                labels, matrix = metrics["class_labels"], metrics["confusion_matrix"]
                fig = go.Figure(data=go.Heatmap(z=matrix, x=labels, y=labels, colorscale="Blues", colorbar_title="Records"))
                fig.update_layout(title="Held-out test confusion matrix", xaxis_title="Predicted", yaxis_title="Actual")
                st.plotly_chart(soc_figure(fig), use_container_width=True)
                st.dataframe(pd.DataFrame(metrics["classification_report"]).T, use_container_width=True)
                report = {key: value for key, value in outcome.items() if key != "test_predictions"}
                st.download_button("Download evaluation report", pd.Series(report).to_json(indent=2, default_handler=str).encode(),
                                   "universal_evaluation_report.json", "application/json")
    except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        st.error(f"Dataset cannot be evaluated: {exc}")

section("Universal evaluation history", "LOCAL SQLITE STORE")
history = list_universal_evaluations()
if history.empty:
    st.caption("No universal evaluations have been recorded yet.")
else:
    st.dataframe(history.drop(columns=["mapping_json", "metrics_json", "dataset_identification"], errors="ignore"),
                 use_container_width=True, hide_index=True)
