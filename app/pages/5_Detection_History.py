from pathlib import Path
import sys
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.history_manager import list_analyses, report_bytes
from src.dashboard_ui import apply_theme, page_header, section, sidebar_brand
apply_theme()
sidebar_brand()
page_header("AUDIT TRAIL", "Detection History & Reports", "Persistent local summaries. Timestamps are analysis times, never incident times.")
history=list_analyses()
if history.empty: st.info("No local analysis summaries yet.")
else:
    term=st.text_input("Search filename or analysis ID")
    if term: history=history[history.filename.str.contains(term,case=False,na=False)|history.id.str.contains(term,case=False,na=False)]
    section("Historical Analysis Summaries", "LOCAL SQLITE STORE")
    st.dataframe(history.drop(columns="report_path"),use_container_width=True)
    selected=st.selectbox("Historical analysis report",history.id.tolist(),format_func=lambda i: f"{history.loc[history.id.eq(i),'filename'].iloc[0]} — {history.loc[history.id.eq(i),'analyzed_at'].iloc[0]}")
    st.download_button("Download selected historical prediction report",report_bytes(selected),f"nids_history_{selected}.csv","text/csv")
