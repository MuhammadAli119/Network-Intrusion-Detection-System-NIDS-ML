import streamlit as st
def summary_cards(results):
    suspicious = int((results["prediction"] == "Attack").sum())
    a, b, c = st.columns(3)
    a.metric("Records analyzed", len(results)); b.metric("Normal traffic", len(results) - suspicious); c.metric("Suspicious traffic", suspicious)
