"""Small reusable presentation primitives for the Streamlit SOC interface."""
from __future__ import annotations
import streamlit as st
from pathlib import Path
from .dashboard_utils import (baseline_category_chart, baseline_distribution_chart, category_chart,
                              distribution_chart, load_baseline_summary, load_report, summary)

def apply_theme() -> None:
    css = Path(__file__).resolve().parents[1] / "assets" / "style.css"
    if css.exists(): st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

def page_header(kicker: str, title: str, subtitle: str) -> None:
    st.markdown(f'<div class="section-kicker">{kicker}</div><h1>{title}</h1><p>{subtitle}</p>', unsafe_allow_html=True)

def info_banner(message: str) -> None:
    st.markdown(f'<div class="info-banner"><span class="info-banner-accent"></span><span>{message}</span></div>', unsafe_allow_html=True)

def metric_card(column, label: str, value: str, detail: str, accent: str = "cyan") -> None:
    column.markdown(f'<div class="metric-card accent-{accent}"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-detail">{detail}</div></div>', unsafe_allow_html=True)

def section(title: str, kicker: str = "") -> None:
    if kicker: st.markdown(f'<div class="section-kicker">{kicker}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-heading">{title}</div>', unsafe_allow_html=True)

def empty_state(message: str) -> None: st.info(message)

def sidebar_brand() -> None:
    st.sidebar.markdown('<div class="soc-brand"><h3>🛡 NIDS SECURITY CENTER</h3><p>Network Intrusion Detection System</p></div>', unsafe_allow_html=True)
    st.sidebar.markdown('<div style="margin:1rem;color:#00D68F;font-size:.78rem">● SYSTEM STATUS: READY</div>', unsafe_allow_html=True)

def model_card(column, title: str, model: str, report: dict) -> None:
    metrics = "".join(f'<span><b>{label}</b> {report.get(key, 0):.1%}</span>' for label, key in (("Accuracy", "accuracy"), ("Precision", "precision"), ("Recall", "recall"), ("F1", "f1")))
    column.markdown(f'<div class="model-card"><div class="metric-label">{title}</div><div class="model-name">{model}</div><div class="model-metrics">{metrics}</div></div>', unsafe_allow_html=True)

def render_overview() -> None:
    """Render the landing page from latest predictions or saved dataset metadata."""
    page_header("SOC OVERVIEW", "Network Security Overview", "AI-Powered Network Intrusion Detection & Traffic Analytics")
    predictions = st.session_state.get("predictions")
    if predictions is not None:
        stats, source = summary(predictions), "Latest uploaded CSV analysis"
        traffic_figure, categories_figure = distribution_chart(predictions), category_chart(predictions)
    else:
        stats, source = load_baseline_summary(), "Saved UNSW-NB15 training dataset baseline"
        if not stats:
            empty_state("No uploaded analysis or saved dataset summary is available yet. Upload a compatible CSV to begin.")
            return
        traffic_figure, categories_figure = baseline_distribution_chart(stats), baseline_category_chart(stats)
        info_banner("Currently displaying saved training-dataset statistics. Upload a network traffic CSV to view new prediction analytics.")
    binary, multi = load_report("binary"), load_report("multiclass")
    cards = st.columns(4)
    metric_card(cards[0], "Total network records", f"{stats['total']:,}", "Training dataset baseline" if predictions is None else "Latest CSV analysis", "cyan")
    metric_card(cards[1], "Normal traffic", f"{stats['benign']:,}", f"{stats['benign_pct']:.1f}% of records", "green")
    metric_card(cards[2], "Detected attacks", f"{stats['attack']:,}", f"{stats['attack_pct']:.1f}% of records", "red")
    metric_card(cards[3], "Official-test attack recall", f"{binary.get('recall', 0):.1%}", "Model evaluation metric", "orange")
    section("Traffic Analytics", "INTERACTIVE VISUALS")
    left, right = st.columns(2)
    left.plotly_chart(traffic_figure, use_container_width=True)
    right.plotly_chart(categories_figure, use_container_width=True)
    section("Model Performance Summary", "SAVED EVALUATION RESULTS")
    left, right = st.columns(2)
    model_card(left, "BINARY CLASSIFICATION", "Gradient Boosting", binary)
    model_card(right, "MULTICLASS CLASSIFICATION", "Random Forest", multi)
    section("Security Insights", "DATA-BASED OBSERVATIONS")
    frequent = max(stats["categories"], key=stats["categories"].get) if stats["categories"] else "No attack category detected"
    st.markdown(f'<div class="insight-panel"><b>Most frequent attack category:</b> {frequent} &nbsp; • &nbsp; <b>Normal traffic:</b> {stats["benign_pct"]:.1f}% &nbsp; • &nbsp; <b>Attack traffic:</b> {stats["attack_pct"]:.1f}% &nbsp; • &nbsp; <b>Total analyzed records:</b> {stats["total"]:,}</div>', unsafe_allow_html=True)
