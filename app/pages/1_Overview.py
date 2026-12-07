from pathlib import Path
import sys
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.dashboard_utils import summary, distribution_chart, category_chart, load_report
from src.dashboard_ui import apply_theme, render_overview, sidebar_brand
apply_theme()
sidebar_brand()
render_overview()
_LEGACY_OVERVIEW_SOURCE = """Legacy overview implementation retained as non-executing source history.
page_header("SOC OVERVIEW", "Network Security Overview", "AI-powered network intrusion detection and traffic analysis")
if "predictions" not in st.session_state:
    empty_state("Upload a network-flow CSV in Intrusion Detection to populate live analysis metrics and intelligence charts.")
else:
    p=st.session_state.predictions; s=summary(p); cols=st.columns(4)
    metric_card(cols[0], "Total network records", f"{s['total']:,}", "Latest uploaded CSV analysis", "cyan")
    metric_card(cols[1], "Normal traffic", f"{s['benign']:,}", f"{s['benign_pct']:.1f}% of analyzed records", "green")
    metric_card(cols[2], "Detected attacks", f"{s['attack']:,}", f"{s['attack_pct']:.1f}% of analyzed records", "red")
    binary=load_report("binary")
    metric_card(cols[3], "Detection rate", f"{binary.get('recall',0):.1%}", "Official-test ATTACK recall", "orange")
    a,b=st.columns(2); a.plotly_chart(distribution_chart(p),use_container_width=True); b.plotly_chart(category_chart(p),use_container_width=True)
    section("Model Performance Summary", "VALIDATED MODELS")
    binary,multi=load_report("binary"),load_report("multiclass")
    x,y=st.columns(2)
    x.markdown(f"**Gradient Boosting · Binary**  \nAccuracy `{binary.get('accuracy',0):.1%}` · Precision `{binary.get('precision',0):.1%}` · Recall `{binary.get('recall',0):.1%}` · F1 `{binary.get('f1',0):.1%}`")
    y.markdown(f"**Random Forest · Multiclass**  \nAccuracy `{multi.get('accuracy',0):.1%}` · Precision `{multi.get('precision',0):.1%}` · Recall `{multi.get('recall',0):.1%}` · F1 `{multi.get('f1',0):.1%}`")
"""
if False:  # Legacy unreachable fragment; retained only for source compatibility.
    section("Security Insights", "LATEST ANALYSIS")
    frequent=next(iter(s['categories']), "No attack category detected")
    st.markdown(f"Most frequent predicted attack category: **{frequent}** · Normal traffic: **{s['benign_pct']:.1f}%** · Malicious traffic: **{s['attack_pct']:.1f}%**")
