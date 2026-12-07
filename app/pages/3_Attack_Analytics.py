from pathlib import Path
import sys
import pandas as pd
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.dashboard_utils import (baseline_category_chart, baseline_distribution_chart, category_chart,
                                 distribution_chart, load_baseline_summary, load_report, summary)
from src.dashboard_ui import apply_theme, page_header, metric_card, section, sidebar_brand
apply_theme()
sidebar_brand()
page_header("THREAT INTELLIGENCE", "Attack Analytics", "Network Traffic Distribution and Threat Intelligence")
predictions = st.session_state.get("predictions")
if predictions is not None:
    stats = summary(predictions)
    traffic_figure, attack_figure = distribution_chart(predictions), category_chart(predictions)
    source = "Latest uploaded CSV prediction results"
else:
    stats = load_baseline_summary()
    if not stats:
        st.warning("No uploaded analysis or saved dataset summary is available.")
        st.stop()
    traffic_figure, attack_figure = baseline_distribution_chart(stats), baseline_category_chart(stats)
    source = "Saved UNSW-NB15 training-dataset baseline"
    st.info("Showing saved baseline statistics. Upload and analyze a CSV to view current prediction results.")

section("Traffic Distribution", source.upper())
left, right = st.columns(2)
left.plotly_chart(traffic_figure, use_container_width=True)
right.plotly_chart(attack_figure, use_container_width=True)

section("Attack Category Comparison", "ANALYSIS SUMMARY")
category_counts = (predictions.loc[predictions.binary_predicted_status.eq("ATTACK"), "predicted_attack_category"].value_counts()
                   if predictions is not None else pd.Series(stats["categories"]))
comparison = category_counts.rename_axis("attack_category").rename("records").reset_index()
if not comparison.empty:
    comparison["attack_share"] = comparison["records"] / comparison["records"].sum() * 100
    comparison = comparison.sort_values("records", ascending=False)
    st.dataframe(comparison, use_container_width=True, hide_index=True)
else:
    st.info("No attack categories were detected in this analysis.")

cards = st.columns(4)
metric_card(cards[0], "Normal traffic", f"{stats['benign_pct']:.1f}%", f"{stats['benign']:,} records", "green")
metric_card(cards[1], "Malicious traffic", f"{stats['attack_pct']:.1f}%", f"{stats['attack']:,} records", "red")
most_frequent = comparison.iloc[0]["attack_category"] if not comparison.empty else "None detected"
metric_card(cards[2], "Frequent category", str(most_frequent), "Highest observed count", "orange")
metric_card(cards[3], "Total analyzed", f"{stats['total']:,}", source, "cyan")

section("Saved Evaluation Results", "MODEL ASSURANCE")
binary, multiclass = load_report("binary"), load_report("multiclass")
left, right = st.columns(2)
left.markdown(f"<div class='model-card'><div class='metric-label'>BINARY · GRADIENT BOOSTING</div><div class='model-metrics'><span><b>Accuracy</b> {binary.get('accuracy', 0):.1%}</span><span><b>F1</b> {binary.get('f1', 0):.1%}</span></div></div>", unsafe_allow_html=True)
right.markdown(f"<div class='model-card'><div class='metric-label'>MULTICLASS · RANDOM FOREST</div><div class='model-metrics'><span><b>Accuracy</b> {multiclass.get('accuracy', 0):.1%}</span><span><b>F1</b> {multiclass.get('f1', 0):.1%}</span></div></div>", unsafe_allow_html=True)
