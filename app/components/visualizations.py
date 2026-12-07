import plotly.express as px
def prediction_chart(results):
    return px.bar(results["prediction"].value_counts().rename_axis("Traffic").reset_index(name="Records"), x="Traffic", y="Records", color="Traffic", color_discrete_map={"Attack":"#ff4b4b", "Benign":"#00cc96"})
