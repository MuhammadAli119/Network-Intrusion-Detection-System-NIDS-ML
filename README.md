# Network Intrusion Detection System (NIDS)

A beginner-friendly, modular machine-learning project that classifies UNSW-NB15 network-flow records as **Benign** or **Attack**. When attack-category labels are available, it also trains a multiclass model. This first release analyses uploaded CSV files; it does not monitor live network traffic.

## Features

- Safe loading and inspection of official UNSW-NB15 CSVs
- Conservative cleaning (infinite values become missing values; useful rows are not silently deleted)
- Leak-free `ColumnTransformer` pipelines with imputation, scaling, and unknown-category-safe one-hot encoding
- Validation-based comparison of Logistic Regression, Decision Tree, Random Forest, KNN, SVM, and Gradient Boosting
- Separate binary and multiclass fitted pipelines, saved with Joblib
- Official testing set reserved for final evaluation only
- Streamlit upload-and-predict dashboard, evaluation charts, and pytest checks

## Dataset

Download `UNSW_NB15_training-set.csv` and `UNSW_NB15_testing-set.csv` from the [official UNSW-NB15 project page](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Put them, unchanged, in `data/raw/`. They are intentionally git-ignored and are never replaced with synthetic records.

## Setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```powershell
python -m pytest tests/ -v
python main.py --task train
python main.py --task evaluate
streamlit run app/app.py
```

Training makes an 80/20 stratified split of the training CSV for model selection. `evaluate` uses the official testing CSV only after a model is saved, writes JSON reports to `reports/`, and saves confusion-matrix/precision–recall charts to `reports/figures/`. Recall is especially important here because a false negative means an attack was missed.

## Project layout

```text
data/raw/                 official input CSVs
data/processed/           optional cleaned CSVs
src/                      loading, cleaning, pipelines, training, prediction, evaluation
app/                      Streamlit dashboard and components
notebooks/                guided learning notebooks
models/                   saved Joblib pipelines (ignored by git)
reports/figures/          generated evaluation and EDA charts
tests/                    focused unit tests
```

## Notebook roadmap

The eight notebook starters correspond to data understanding, cleaning, EDA, feature engineering, binary and multiclass classification, unsupervised learning, and evaluation. Begin with `01_data_understanding.ipynb`. EDA charts should be saved under `reports/figures/`.

## Limitations and future work

Model quality depends on the downloaded dataset, feature definitions, and validation results; this repository does not invent metrics. K-Means clusters are not inherently attack labels. Future authorized live monitoring could collect flows through Wireshark, Zeek, or CICFlowMeter, but raw packets must first be converted into exactly compatible flow features and pass through this same trained preprocessing pipeline.

## Screenshots

Add dashboard and evaluation screenshots here after you run the application.
