from pathlib import Path
import sys
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.dashboard_utils import load_comparison, load_report, performance_chart
from src.dashboard_ui import apply_theme, page_header, section, sidebar_brand
apply_theme()
sidebar_brand()
page_header("MODEL ASSURANCE", "Machine Learning Model Performance", "Saved development comparisons and official held-out test metrics. No metrics are regenerated here.")
for task, chosen in (("binary", "Gradient Boosting"), ("multiclass", "Random Forest")):
    st.header(f"{task.title()} classification — selected: {chosen}")
    try:
        table=load_comparison(task); metrics=[c for c in ["model","accuracy","precision","recall","f1","macro_f1","weighted_f1","training_seconds","prediction_seconds","training_rows"] if c in table]
        st.plotly_chart(performance_chart(table, f"{task.title()} model comparison"),use_container_width=True)
        st.dataframe(table[metrics],use_container_width=True)
        report=load_report(task)
        if report:
            st.caption("Official held-out test-set metrics")
            st.json({k:report[k] for k in ("accuracy","precision","recall","f1","roc_auc") if k in report})
        section("Saved Confusion Matrices", f"{task.upper()} VALIDATION RESULTS")
        image_columns = st.columns(3)
        for index, model in enumerate(table["model"].tolist()):
            image = Path(__file__).resolve().parents[2] / "results" / task / f"{model}_confusion_matrix.png"
            if image.exists():
                suffix = " · selected" if model == chosen.lower().replace(" ", "_") else ""
                image_columns[index % 3].image(str(image), caption=f"{model.replace('_', ' ').title()}{suffix}")
    except FileNotFoundError as exc: st.warning(str(exc))
