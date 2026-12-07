from pathlib import Path
import sys
import pandas as pd
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.dashboard_utils import MAX_UPLOAD_BYTES, analyze_traffic, required_features, summary, validate_upload
from src.history_manager import save_analysis
from src.dashboard_ui import apply_theme, page_header, metric_card, section, sidebar_brand
apply_theme()
sidebar_brand()
page_header("CSV ANALYSIS", "Network Intrusion Detection", "Upload a compatible network-flow CSV for offline, two-stage ML analysis.")
st.caption("The saved Gradient Boosting model detects attacks first; the saved Random Forest model categorizes only predicted attacks.")
upload=st.file_uploader("Upload network traffic CSV",type="csv")
if upload:
    try:
        if upload.size > MAX_UPLOAD_BYTES: raise ValueError("CSV exceeds the 100 MB limit.")
        frame=pd.read_csv(upload)
        validate_upload(frame)
        a,b,c=st.columns(3)
        metric_card(a,"Uploaded file",upload.name,"CSV ready for validation","cyan"); metric_card(b,"File size",f"{upload.size/1024:.1f} KB",f"{len(frame):,} records","cyan"); metric_card(c,"Schema status","VALID", "Required features are checked before inference", "green")
        if st.button("Analyze uploaded traffic",type="primary"):
            with st.spinner("Using saved pipelines — no model retraining..."):
                p=analyze_traffic(frame); st.session_state.predictions=p; st.session_state.analysis_filename=upload.name
                s=summary(p); save_analysis(upload.name,p,s); st.success("Prediction complete. Derived report saved to local history.")
        if "predictions" in st.session_state:
            s=summary(st.session_state.predictions); a,b,c=st.columns(3); metric_card(a,"Normal",f"{s['benign']:,}",f"{s['benign_pct']:.1f}% benign","green"); metric_card(b,"Attacks",f"{s['attack']:,}",f"{s['attack_pct']:.1f}% malicious","red"); metric_card(c,"Status","COMPLETE","Predictions, not confirmed incidents","cyan")
            section("Detection Results", "PREDICTED TRAFFIC")
            st.dataframe(st.session_state.predictions.head(100),use_container_width=True)
            st.download_button("Download prediction report",st.session_state.predictions.to_csv(index=False).encode(),"nids_prediction_report.csv","text/csv")
    except (ValueError,pd.errors.ParserError,UnicodeDecodeError) as exc: st.error(f"CSV cannot be analyzed: {exc}")
with st.expander("Required input columns"): st.code("\n".join(required_features()))
