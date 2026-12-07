"""NIDS Security Center landing page: uploaded-CSV analysis only."""
from pathlib import Path
import sys
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.dashboard_ui import apply_theme, render_overview, sidebar_brand

st.set_page_config(page_title="NIDS Security Center", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")
apply_theme()
sidebar_brand()
render_overview()

_LEGACY_SINGLE_PAGE_SOURCE = """Legacy single-page implementation retained as non-executing source history.

st.set_page_config(page_title="NIDS Dashboard", page_icon="🛡️", layout="wide")
st.title("🛡️ Network Intrusion Detection System")
st.caption("Offline CSV analysis with UNSW-NB15-trained models — not live network monitoring.")
page = st.sidebar.radio("Navigate", ["Home / Overview", "Upload Network Traffic CSV", "Intrusion Detection", "Attack Analytics", "Model Performance", "Prediction Results"])
if page == "Home / Overview": st.info("Upload a network-flow CSV and use Intrusion Detection after training a binary model.")
elif page == "Upload Network Traffic CSV":
    uploaded = st.file_uploader("Traffic CSV", type="csv")
    if uploaded: st.session_state["traffic"] = pd.read_csv(uploaded); st.success("CSV loaded."); st.dataframe(st.session_state["traffic"].head())
elif page == "Intrusion Detection":
    if "traffic" not in st.session_state: st.warning("Upload a CSV first.")
    elif st.button("Analyze traffic"):
        try: st.session_state["results"] = predict_dataframe(st.session_state["traffic"]); st.success("Analysis complete.")
        except (FileNotFoundError, ValueError) as e: st.error(str(e))
elif page in ("Attack Analytics", "Prediction Results"):
    if "results" not in st.session_state: st.warning("Run intrusion detection first.")
    else:
        results = st.session_state["results"]; summary_cards(results); st.plotly_chart(prediction_chart(results), use_container_width=True); st.dataframe(results.head(100)); st.download_button("Download predictions CSV", results.to_csv(index=False), "nids_predictions.csv", "text/csv")
else:
    try:
        model = load_model(); st.write("Binary model loaded:", type(model.named_steps["model"]).__name__); st.info("Run `python main.py --task evaluate` to generate official held-out metrics and confusion matrices.")
    except FileNotFoundError as e: st.warning(str(e))
"""
