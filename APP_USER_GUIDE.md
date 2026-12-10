# NIDS Security Center — User and QA Guide

## 1. What this application is

NIDS Security Center is an **offline network-flow CSV analysis application**. It uses saved machine-learning models trained on the UNSW-NB15 dataset to inspect records in a CSV file. For every uploaded network-flow record, it first predicts either **BENIGN** or **ATTACK**. For records predicted as attacks, it then predicts an attack category such as `Exploits`, `DoS`, or `Reconnaissance`.

It is designed for someone who has a compatible network-flow CSV and wants a simple visual way to review possible malicious traffic, download the predicted results, and retain a small local audit trail of previous analyses.

This is **not** a live network monitor, packet capture tool, firewall, SIEM, alerting system, user-management portal, or web API. It does not capture traffic from an adapter, receive syslog, watch a folder, send notifications, block traffic, or make decisions in real time.

### Main features verified in the source

| Feature | What it does |
|---|---|
| Overview | Shows either saved UNSW-NB15 training-data baseline figures or figures from the latest analysis in this browser session. |
| Intrusion Detection | Uploads one compatible CSV, runs the two-stage prediction process, displays up to 100 result rows, saves a derived local history report, and downloads the current report. |
| Attack Analytics | Shows traffic/attack-category charts, a category comparison table, and summary cards. |
| Model Performance | Shows previously saved model-comparison tables, validation confusion matrices, and saved official-test metrics. It does not retrain or recalculate metrics. |
| Detection History & Reports | Searches local analysis summaries stored in SQLite and downloads a selected stored derived report. |
| Universal Dataset Evaluation | Inspects an uploaded dataset schema, blocks unsafe UNSW-model use, and can train/test a separate local model when real labels are available. |
| Command-line training/evaluation | Trains models from the official source CSVs, evaluates saved models on the official test CSV, and runs exploratory K-Means clustering. |

### Who it is for

The app is suitable for an app owner, analyst, student, or lab user who understands that a model prediction is an indicator for review, not proof of an incident. The UI itself says that the results are predictions, not confirmed incidents.

### Accounts, roles, and settings

There are **no user accounts, registration, login, logout, roles, passwords, account-management pages, or user settings** in the source code. Anyone who can launch the local Streamlit app can use all pages and can view/download its local analysis history. There is only one effective role: local user/operator.

## 2. Before you start

### What is already present in this project

The repository contains saved binary and multiclass models under `models/`, development comparison data under `results/`, and official-test evaluation reports under `reports/`. The application can therefore be started without retraining, provided the Python packages are installed.

The source inspection also found one existing history entry in `data/nids_history.sqlite3`, with a derived CSV report in `data/history_reports/`. It contains three analyzed records and is an existing project artifact, not a fresh test performed for this guide.

### Install and run locally

Open PowerShell in the project root, then run:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/app.py
```

Streamlit will print a local URL (normally `http://localhost:8501`). Open that address in your browser. The landing page is **Network Security Overview**. Use the left sidebar to move between pages.

No `.env` file, API key, secret, cloud credential, external API, database server, or network service is required by the application code. It uses files on the local machine, including a local SQLite database.

### Prepare a compatible CSV

The uploaded CSV must:

- Be a readable comma-separated CSV.
- Contain at least one data row.
- Be 100 MB or smaller.
- Contain 250,000 rows or fewer.
- Include every feature expected by the saved binary model. The current saved model requires these 42 columns:

```text
dur, proto, service, state, spkts, dpkts, sbytes, dbytes, rate, sttl,
dttl, sload, dload, sloss, dloss, sinpkt, dinpkt, sjit, djit, swin,
stcpb, dtcpb, dwin, tcprtt, synack, ackdat, smean, dmean, trans_depth,
response_body_len, ct_srv_src, ct_state_ttl, ct_dst_ltm,
ct_src_dport_ltm, ct_dst_sport_ltm, ct_dst_src_ltm, is_ftp_login,
ct_ftp_cmd, ct_flw_http_mthd, ct_src_ltm, ct_srv_dst, is_sm_ips_ports
```

`id`, `label`, and `attack_cat` are **not required** for upload. If `label` and/or `attack_cat` are supplied, they are copied into the immediate download as `actual_label` and/or `actual_attack_cat`; they are not used as inputs to the models and are not saved to history. This makes a labeled official test file useful for checking predictions, but labels are optional for normal analysis.

The included official test data (`data/raw/UNSW_NB15_testing-set.csv`) is the best available realistic test input. Do not alter that source file. If you want a smaller manual test, make a separate copy containing a few complete rows while preserving the 42 required columns.

## 3. Feature-by-feature guide

### Sidebar navigation

After launching the app, look at the left sidebar below **NIDS SECURITY CENTER**. Click a page name to navigate:

1. **Overview** / **Network Security Overview** — landing information.
2. **Intrusion Detection** — upload and analyze a CSV.
3. **Attack Analytics** — charts and category counts.
4. **Model Performance** — saved model results.
5. **Detection History** — prior local reports.

The exact page labels are Streamlit's page navigation labels derived from the filenames. There is no separate Home button and no logout option.

### A. Network Security Overview

**Where:** Open the app landing page or click **Overview** in the sidebar.

**Purpose:** See a high-level summary before or after an upload.

When no analysis has been completed in the current browser session, this page displays a saved training-dataset baseline. The source metadata records 175,341 training records: 56,000 benign and 119,341 attack-labeled records. It also displays the saved official binary-model attack recall if its report exists.

After using **Analyze uploaded traffic**, the same page switches to the latest in-memory prediction results for this browser session.

What you can see:

- **Total network records** — number of baseline records or records in the latest analysis.
- **Normal traffic** — binary predictions marked `BENIGN`.
- **Detected attacks** — binary predictions marked `ATTACK`.
- **Official-test attack recall** — a saved evaluation metric, not a live detection percentage.
- **Traffic distribution** — doughnut chart of benign vs. attack records.
- **Attack category distribution** — bar chart for predicted attack categories.
- **Model Performance Summary** — cards hard-coded to describe Gradient Boosting (binary) and Random Forest (multiclass), matching the currently saved training metadata.
- **Security Insights** — most frequent category and traffic percentages.

How to use it:

1. Open **Overview** before uploading to inspect the saved baseline.
2. Go to **Intrusion Detection** and complete an analysis.
3. Return to **Overview**.
4. Confirm that the cards and charts now reflect your just-analyzed file rather than the baseline banner.

Example: Upload 100 compatible flows. If 12 receive `ATTACK`, the page should show 100 total records, 88 normal traffic, 12 detected attacks, and category counts totaling 12.

### B. Intrusion Detection

**Where:** Sidebar → **Intrusion Detection**.

**Purpose:** This is the main working page. It validates, predicts, displays, downloads, and records an analysis.

Controls and results:

| UI item | What it does |
|---|---|
| **Upload network traffic CSV** | Opens a file picker. Select one `.csv` file. It does not analyze the file by itself. |
| Uploaded file card | Shows the chosen filename. |
| File size card | Shows the file size in KB and number of parsed rows. |
| Schema status card | Shows `VALID` only after the required input columns pass validation. |
| **Analyze uploaded traffic** | Runs saved models; no retraining occurs. Saves a new derived local history report if successful. |
| Normal / Attacks / Status cards | Appear after an analysis in the current session. |
| Detection Results table | Shows the first 100 derived prediction rows. |
| **Download prediction report** | Downloads the full current-session report as `nids_prediction_report.csv`. |
| **Required input columns** expander | Opens the current model's required 42-column schema. |

Step-by-step:

1. Click **Intrusion Detection**.
2. Click **Browse files** in **Upload network traffic CSV**.
3. Choose a compatible CSV, preferably the official testing CSV for a first realistic run.
4. Wait for the three validation cards. Confirm **Schema status** says `VALID`.
5. Click **Analyze uploaded traffic**.
6. Wait for the “Prediction complete. Derived report saved to local history.” confirmation.
7. Review the Normal and Attacks cards and the first 100 records in **Detection Results**.
8. Click **Download prediction report** to save the full CSV locally.
9. Open **Detection History** to confirm that a new analysis summary was added.

What the prediction process means:

1. The binary Gradient Boosting pipeline labels every row `BENIGN` or `ATTACK`.
2. Only rows marked `ATTACK` go to the multiclass Random Forest pipeline.
3. Benign rows receive `Normal Traffic` as both category and result.
4. Attack rows receive a predicted category and normally receive `Attack category predicted` as the result.
5. If the multiclass model returns `Normal` or `benign` for a binary-attack row, the result is instead `Inconsistent: binary ATTACK, multiclass normal`.

The displayed/downloaded report contains:

| Column | Meaning |
|---|---|
| `record_number` | 1-based row number in the uploaded file. |
| `binary_predicted_status` | `BENIGN` or `ATTACK`. |
| `predicted_attack_category` | `Normal Traffic` for benign predictions, otherwise the multiclass category. |
| `detection_result` | Explanation of the derived result, including the inconsistency case. |
| `actual_label` | Present only if the uploaded file had a `label` column. |
| `actual_attack_cat` | Present only if the uploaded file had an `attack_cat` column. |

Practical example: Upload the official testing CSV. The report will include `actual_label` and `actual_attack_cat`, so you can filter the downloaded report to compare predictions with those supplied labels. The app does not calculate per-upload accuracy, however; that comparison must be performed manually or with a separate analysis.

### C. Attack Analytics

**Where:** Sidebar → **Attack Analytics**.

**Purpose:** Explore the distribution of the latest analysis, or the saved training baseline if you have not analyzed a CSV in this browser session.

What you can see:

- A traffic doughnut chart (BENIGN / ATTACK).
- An attack-category bar chart.
- **Attack Category Comparison**, a table with `attack_category`, `records`, and `attack_share`.
- Cards for normal percentage/count, malicious percentage/count, the most frequent category, and the total analyzed records.
- Two saved assurance cards with accuracy and F1 for the binary and multiclass models.

Step-by-step:

1. First run an analysis in **Intrusion Detection** if you want your own figures.
2. Click **Attack Analytics**.
3. Check the source caption. It says either **Latest uploaded CSV prediction results** or **Saved UNSW-NB15 training-dataset baseline**.
4. Hover over charts to see values.
5. Inspect the category table. `attack_share` is the percentage among attack predictions only, not among all traffic.

Example: With 12 predicted attacks, if 6 are `Exploits`, the table should show 6 records and 50% attack share for `Exploits`.

### D. Machine Learning Model Performance

**Where:** Sidebar → **Model Performance**.

**Purpose:** Review results saved at training/evaluation time. This page is read-only; its controls do not run a new test or update models.

For both binary and multiclass classification, the page shows:

- A grouped chart comparing accuracy, precision, recall, and F1 of six candidates.
- A table of model name, those metrics, training time, prediction time, and training rows.
- Saved official held-out test metrics (where a report file exists).
- Saved validation confusion-matrix images for each candidate.

Current source facts:

- Candidate models: Logistic Regression, Decision Tree, Random Forest, KNN, SVM, and Gradient Boosting.
- Binary selection rule: highest validation attack recall, then F1, then precision. The saved selected binary model is **Gradient Boosting**.
- Multiclass saved selected model is **Random Forest**.
- The table's metric values are saved development-validation values; they are not recomputed when you open the page.
- The official binary report reports 84.57% accuracy, 78.72% precision, 98.65% attack recall, and 87.57% F1. The official multiclass report reports 67.62% accuracy and 72.16% weighted F1. These are historical saved outputs for the included model/data artifacts, not a guarantee for a new upload.

Step-by-step:

1. Click **Model Performance**.
2. Review the binary chart and table first. Compare the models, especially recall if missed attacks matter most to you.
3. Read the **Official held-out test-set metrics** JSON below each table.
4. Scroll to the confusion matrices. For each image, read rows as actual classes and columns as predictions according to the displayed chart labels.
5. Repeat for multiclass classification, paying special attention to lower-performing rare categories.

### E. Detection History & Reports

**Where:** Sidebar → **Detection History**.

**Purpose:** Review and download persistent summaries from previously completed analyses.

The history feature uses a local SQLite database at `data/nids_history.sqlite3` and derived report CSV files in `data/history_reports/`.

Controls:

| UI item | What it does |
|---|---|
| **Search filename or analysis ID** | Filters records whose filename or UUID contains your text. Search is case-insensitive. |
| Historical Analysis Summaries table | Shows stored IDs, UTC analysis time, filename, totals, benign/attack counts, and category names. |
| **Historical analysis report** | Dropdown for selecting one stored history entry. The label shows filename and analysis time. |
| **Download selected historical prediction report** | Downloads the stored derived CSV for the selected entry. |

Step-by-step:

1. Complete an analysis in **Intrusion Detection**.
2. Open **Detection History & Reports**.
3. Confirm your uploaded filename appears near the top of the table.
4. Optionally type part of the filename or analysis ID in **Search filename or analysis ID**.
5. Choose the correct entry from **Historical analysis report**.
6. Click **Download selected historical prediction report**.

Important privacy/data detail: the history copy stores only the derived columns `record_number`, `binary_predicted_status`, `predicted_attack_category`, and `detection_result`. It does **not** store your uploaded raw feature values, actual labels, prediction confidence, or the original upload. The filename, UTC timestamp, summary counts, category summary, and path to the report are saved in SQLite.

There is no UI button to delete, edit, rename, export all history, or clear history.

## 4. Complete user journey

1. Install requirements and start the app with `streamlit run app/app.py`.
2. Open the local Streamlit URL in a browser.
3. On **Network Security Overview**, inspect the baseline and understand that it is not live traffic.
4. Click **Intrusion Detection**.
5. Select a complete compatible CSV.
6. Confirm `VALID` schema status, then click **Analyze uploaded traffic**.
7. Review the on-page result cards and rows.
8. Click **Download prediction report** if you need the full current-session result, including optional reference labels.
9. Click **Attack Analytics** to review the distribution and category breakdown.
10. Click **Detection History & Reports** to confirm a persistent derived report was created and download it if needed later.
11. Click **Model Performance** when you need context about saved model comparisons and historical official-test metrics.
12. Close the browser tab or stop the Streamlit process (`Ctrl+C` in PowerShell) when finished. There is no app logout because there is no login.

## 5. Manual testing guide

### Recommended test data

Use a separate copy of the included `data/raw/UNSW_NB15_testing-set.csv` for a realistic positive test. It has the expected schema and labels. Do not edit the original source dataset.

For a quick valid test, make a separate CSV with two or three complete rows copied from the official test file, retaining all 42 required feature columns. You may retain `id`, `label`, and `attack_cat` to make comparison easier.

### Positive tests

| ID | Steps | Expected result |
|---|---|---|
| P-01 Start app | Run `streamlit run app/app.py`; open the shown URL. | Overview loads. Before an upload it identifies saved training baseline data. |
| P-02 Valid upload | Go to **Intrusion Detection**; choose the official test CSV or a complete copied subset. | File name/size/row cards show and schema status is `VALID`. |
| P-03 Analyze | With a valid CSV selected, click **Analyze uploaded traffic** once. | Spinner runs, then a success message appears. Normal/Attacks cards and results table appear. |
| P-04 Download immediate report | After P-03, click **Download prediction report** and open the file. | CSV contains at least the four derived result columns. If source labels were present, it also has `actual_label`/`actual_attack_cat`. Row count equals upload row count. |
| P-05 Overview updates | After P-03, click **Overview**. | Total, normal, attack, charts, and insight describe the latest analysis rather than the training baseline. |
| P-06 Analytics updates | After P-03, click **Attack Analytics**. | Caption says latest uploaded results. Counts in the traffic chart/cards match P-03. Category-table record counts total the attack count. |
| P-07 History persists | After P-03, click **Detection History**. | New filename/summary appears. Select it and download its report. Stored report has the four derived columns and matching record count. |
| P-08 Search history | Enter a distinctive part of the uploaded filename in **Search filename or analysis ID**. | Table filters to matching items. Clear the box to restore the list. |
| P-09 Model page | Open **Model Performance**. | Both binary and multiclass comparison tables, available metrics, and saved confusion matrices load without retraining. |
| P-10 Restart history check | Stop Streamlit, restart it, then open **Detection History**. | The history entry remains, because it is stored locally in SQLite. Latest-session overview/analytics results return to baseline until another analysis runs. |

### Negative and boundary tests

| ID | Steps / sample input | Expected result |
|---|---|---|
| N-01 Missing column | Upload a copy missing `proto` (or any listed required field). | Error says the CSV is missing required feature columns and names the missing field. No analysis should be saved. |
| N-02 Empty data | Upload a CSV containing headers but no data rows. | Error says the uploaded CSV has no data rows. |
| N-03 Wrong format | Select a malformed CSV / text file renamed as `.csv`. | A CSV parsing/read error is displayed. |
| N-04 Too many rows | Upload a compatible file with 250,001 rows. | Error says the limit is 250,000 rows per analysis. |
| N-05 Too large | Upload a CSV over 100 MB. | Error says the CSV exceeds the 100 MB limit. |
| N-06 Unknown categorical value | In a copied valid row, change `proto` to a new text value such as `qa_test_proto`; retain all columns. | The schema passes and prediction should complete because the fitted encoder ignores unseen categories. This tests schema/model behavior, not prediction quality. |
| N-07 Labels optional | Upload a valid 42-column copy with `label` and `attack_cat` removed. | Analysis completes. Immediate download omits `actual_label` and `actual_attack_cat`. |
| N-08 Repeated click | Click **Analyze uploaded traffic** twice for the same selected file. | Each click can create a new history entry. This is an observed behavioral risk, not deduplication. |

### How to verify result consistency

For each successful run:

1. Record the uploaded row count.
2. In the immediate downloaded report, verify the row count matches it and `record_number` runs from 1 through that total.
3. Count `ATTACK` values. It must equal the on-page Attacks card and the sum of attack-category table `records`.
4. Count `BENIGN` values. It must equal the Normal card.
5. Check every `BENIGN` row has `Normal Traffic` category and result.
6. Check every `ATTACK` row either says `Attack category predicted` or the explicit `Inconsistent: binary ATTACK, multiclass normal` message.
7. In Detection History, verify total/benign/attack counts match the just-completed run.

Do not judge a result as correct merely because a row says `ATTACK`: model output requires analyst validation against labels, traffic context, or an approved security investigation process.

## 6. Backend, data, models, and integrations

### Architecture

The application is a local Python/Streamlit project, not a separate frontend/backend service architecture:

| Layer | Actual implementation |
|---|---|
| User interface | Streamlit app in `app/app.py` and `app/pages/`. |
| Presentation / charts | Streamlit, Plotly, CSS in `assets/style.css`. |
| Prediction service | Python functions in `src/dashboard_utils.py` and `src/predict.py`, called in-process by Streamlit. |
| Models | Joblib-serialized scikit-learn pipelines in `models/binary/` and `models/multiclass/`. |
| Persistent history database | Local SQLite file `data/nids_history.sqlite3`. |
| Persistent history reports | Derived CSV files in `data/history_reports/`. |
| Training/evaluation outputs | CSV/JSON/PNG artifacts in `results/` and `reports/`. |
| External APIs | None found. |
| Authentication | None found. |

There are no REST endpoints, GraphQL endpoints, webhooks, OAuth flows, third-party SDK clients, network database connections, or cloud integrations in the code inspected.

### What happens when you upload and analyze

1. Pandas reads the selected CSV in the Streamlit process.
2. The app checks file size, non-empty rows, row limit, and required feature names.
3. It loads the saved binary model pipeline from `models/binary/best_model.pkl` and validates/reorders the expected features.
4. The binary pipeline performs its own fitted preprocessing: median imputation for numeric values, most-frequent imputation and one-hot encoding for categorical values, and model-specific scaling where applicable.
5. It predicts `Benign` or `Attack` for each row.
6. It loads the saved multiclass pipeline from `models/multiclass/best_model.pkl` only for rows predicted as attacks.
7. It builds the smaller derived report described above.
8. The immediate report is held in Streamlit session state, so it is available until the browser session changes/restarts.
9. A history record and a derived-only CSV are written locally.

Raw uploaded feature values are not intentionally written by the history manager. The application does, however, read them into the running Streamlit process to make predictions. The immediate browser download can include uploaded labels when they exist.

### Training and evaluation commands

These are project-maintenance commands, not dashboard controls:

```powershell
python main.py --task train
python main.py --task evaluate
python main.py --task cluster
```

- `train` reads the official training CSV in `data/raw/`, trains/comparisons six algorithms for binary and multiclass tasks, and overwrites saved model/output artifacts.
- `evaluate` reads the official testing CSV and evaluates saved models, producing JSON reports and PNG charts.
- `cluster` runs K-Means comparisons. Cluster IDs are explicitly not treated as attack labels and are not used by the dashboard.

Training expects `data/raw/UNSW_NB15_training-set.csv`; evaluation expects `data/raw/UNSW_NB15_testing-set.csv`. These raw files are required for those commands but are not required merely to run the already-saved dashboard models.

### Data and model scope

The source code deliberately excludes `id`, `label`, and `attack_cat` from model feature inputs. It excludes `attack_cat` to prevent label leakage into binary attack prediction. The saved models expect 42 flow feature columns (listed in the setup section).

The training process performs a stratified 80/20 development split from the official training data. It reserves the official testing dataset for the `evaluate` command. It limits training rows for some resource-intensive candidate algorithms; the Model Performance page exposes the saved `training_rows` value, so comparisons should be interpreted with that detail in mind.

## 7. Known issues, limitations, and items that only appear implemented

### Verified working from code and automated tests

- The project includes seven pytest tests; they were run during this review and all **7 passed**.
- Tests verify missing-file guidance, dataset-summary labels, loading the local official raw datasets, required-column rejection, unknown categorical preprocessing, target exclusion, and the candidate-model list.
- Saved models, saved reports, model-comparison CSVs, confusion-matrix images, and a local history database/report are present in this checkout.
- The main dashboard upload/predict/history pathways are implemented in source code.

### Important limitations and likely issues

1. **No live monitoring.** The app only analyzes an uploaded CSV; it cannot see current network activity.
2. **No authentication or roles.** There is no login, registration, logout, user profile, access control, or role separation. Local users share history.
3. **No server API.** There are no endpoints for another system to submit traffic or retrieve predictions.
4. **No upload accuracy calculation.** Optional actual labels appear in the immediate download, but the app does not calculate confusion matrices, accuracy, or discrepancies for an uploaded labeled CSV.
5. **History is local and limited.** It retains derived prediction results and filenames on the local filesystem. There is no UI deletion/retention policy, export-all function, or database backup/restore workflow.
6. **Repeated analysis is not deduplicated.** Re-clicking **Analyze uploaded traffic** saves another history record, even for the same file and predictions.
7. **Potential stale display after selecting another file.** Results are kept in Streamlit session state. If you choose a new valid file but do not click Analyze, the page can still show/download the prior analysis results. Always click Analyze and verify the filename before relying on results.
8. **Current result rows are capped visually at 100.** The immediate download includes all rows, but the on-page Detection Results table only displays the first 100.
9. **Immediate vs. historical report differ.** Immediate downloads may have `actual_label`/`actual_attack_cat`; history downloads intentionally omit those and raw data. Confidence is calculated by the general prediction helper when supported but is not included in the dashboard's derived report or displayed in its UI.
10. **Hard-coded model labels in several UI cards.** Overview and analytics describe Gradient Boosting for binary and Random Forest for multiclass rather than reading the model choice dynamically each time. These labels match the saved metadata currently, but could become wrong after future retraining selects a different model.
11. **Model quality varies greatly by task/category.** Saved official binary attack recall is high (98.65%) but precision is 78.72%, indicating false positives. Multiclass overall accuracy is 67.62%, and saved class-level performance is much weaker for some rare categories. Do not treat a category as confirmed solely from this app.
12. **The model is UNSW-NB15-schema dependent.** A generic CSV or raw packet capture will fail validation or be inappropriate without a compatible flow-feature conversion process. Unknown categorical values are tolerated, but missing feature names are not.
13. **Upload constraints are enforced after parsing.** The code reads the CSV before checking row count; very large but under-100-MB files may still use noticeable memory while parsing.
14. **No automated UI/end-to-end tests were found.** The passing tests are focused unit tests. They do not demonstrate every Streamlit button/page in a browser.
15. **No app-level configuration or environment variables.** This is simple to start, but it also means no configurable data-retention, authentication, model-selection, upload-size, or deployment settings are exposed to an owner.

### Features present in code but not dashboard features

- K-Means clustering can be launched only by the `cluster` command; its output is not shown in the Streamlit pages.
- Optional feature engineering (`log_dur`) exists as an experimental helper but is not used by dashboard prediction.
- A tuning helper for random forest exists internally but is not exposed by the command-line argument parser or dashboard.
- Legacy single-page snippets remain as non-executing strings/unreachable code. They do not create user-visible screens or controls.

## 8. Practical manual QA checklist

Mark each item as you test it.

### Setup and launch

- [ ] **Not Tested** — Dependencies install successfully from `requirements.txt`.
- [ ] **Not Tested** — `streamlit run app/app.py` starts without an import/model error.
- [ ] **Not Tested** — The browser opens Network Security Overview and sidebar navigation is visible.
- [ ] **Not Tested** — No login, registration, account menu, settings screen, or logout control is presented (expected behavior).

### Overview page

- [ ] **Not Tested** — Before an analysis, the page states it is showing the saved training-dataset baseline.
- [ ] **Not Tested** — Baseline cards and both charts load.
- [ ] **Not Tested** — After a successful analysis, cards/charts change to the latest uploaded analysis.
- [ ] **Not Tested** — Overview attack count matches Intrusion Detection attack count.

### Intrusion Detection page

- [ ] **Not Tested** — Required input columns expander lists the 42 expected feature names.
- [ ] **Not Tested** — A complete compatible CSV shows `VALID` schema status.
- [ ] **Not Tested** — Clicking Analyze yields a success message and result cards.
- [ ] **Not Tested** — The displayed table shows the expected derived columns.
- [ ] **Not Tested** — The immediate downloaded report has one row per uploaded row.
- [ ] **Not Tested** — Optional labels appear in immediate download only when input contained them.
- [ ] **Not Tested** — Input missing one required feature produces a useful error and no saved history.
- [ ] **Not Tested** — Empty CSV produces a useful error.
- [ ] **Not Tested** — Malformed CSV produces a useful error.
- [ ] **Not Tested** — Over-limit row/file-size handling produces a useful error.
- [ ] **Not Tested** — A valid file with an unknown categorical value can be analyzed.
- [ ] **Not Tested** — Repeated Analyze clicks are understood/tested as creating separate history entries.

### Attack Analytics page

- [ ] **Not Tested** — Page identifies whether it is using baseline or latest uploaded prediction results.
- [ ] **Not Tested** — Traffic distribution counts agree with Intrusion Detection cards.
- [ ] **Not Tested** — Attack-category table sums to predicted attack count.
- [ ] **Not Tested** — Empty/no-attack behavior shows the intended no-category message.

### Model Performance page

- [ ] **Not Tested** — Binary comparison chart/table load.
- [ ] **Not Tested** — Multiclass comparison chart/table load.
- [ ] **Not Tested** — Saved official metrics appear where report files exist.
- [ ] **Not Tested** — Available saved confusion matrices render.
- [ ] **Not Tested** — Opening this page does not retrain models or change timestamps/artifacts unexpectedly.

### Detection History page

- [ ] **Not Tested** — A completed analysis appears with filename, counts, and timestamp.
- [ ] **Not Tested** — Search filters by partial filename.
- [ ] **Not Tested** — Search filters by partial analysis ID.
- [ ] **Not Tested** — Selected history download works.
- [ ] **Not Tested** — Historical report has derived fields only and excludes raw uploaded feature columns/optional actual labels.
- [ ] **Not Tested** — History remains after restarting Streamlit.

### Cross-page and safety checks

- [ ] **Not Tested** — `BENIGN + ATTACK = total` in each successful run.
- [ ] **Not Tested** — Every benign row has `Normal Traffic` category/result.
- [ ] **Not Tested** — Every attack row has a category and an allowed result message.
- [ ] **Not Tested** — Immediate report totals match History totals for the same run.
- [ ] **Not Tested** — You verify the new file name and click Analyze before trusting results, avoiding stale session-state output.
- [ ] **Not Tested** — You treat model output as a triage signal and validate material security conclusions outside the app.

## 9. Source basis for this guide

This guide is based on the implemented project files, including `app/`, `src/`, `main.py`, `requirements.txt`, saved model metadata, saved result/report artifacts, the SQLite history structure, and the tests in `tests/`. It does not claim that any behavior was verified through a live browser session or external network integration; where browser interaction is described, it follows the actual Streamlit control flow in the source.

## 10. Universal Dataset Evaluation

### Purpose and navigation

Open the Streamlit sidebar and click **Universal Dataset Evaluation**. This page is separate from the original Intrusion Detection page; the original UNSW-NB15 workflow and saved models are unchanged.

Use this page for a CSV from another NIDS source, a custom network-flow export, or an AI-generated dataset. The app first examines its columns and data types. It does not decide compatibility from the filename.

### Safe operating modes

| Mode | When it is available | What it does |
|---|---|---|
| Existing UNSW model prediction | Every one of the 42 required UNSW feature names is present exactly. | Uses the original saved UNSW Gradient Boosting and Random Forest pipelines, with their original fitted preprocessing. It never retrains or overwrites them. |
| Existing UNSW external evaluation | Same full compatibility condition, plus a selected ground-truth column. | Runs the fixed UNSW binary model and reports external binary metrics against the supplied labels. It does not train on the upload. |
| Dataset-specific supervised evaluation | A real ground-truth column is selected. | Creates a new local model under `models/universal/`, using stratified 60% training, 20% validation, and 20% held-out test records. |
| No safe prediction mode | The schema is incompatible and no label is available. | The app reports the limitation rather than fabricating a prediction or metric. |

For the dataset-specific mode, select **Random Forest**, **Logistic Regression**, or **Gradient Boosting**. The selected label and recognised identifier columns are excluded from model features. Numeric missing values are median-imputed; categorical missing values are most-frequent-imputed and unknown test categories are safely ignored by one-hot encoding.

### How to use it

1. Click **Universal Dataset Evaluation**.
2. Use **Upload network intrusion dataset CSV** to select a CSV smaller than 100 MB with no more than 250,000 records and 500 columns.
3. Read **Dataset identification**. Its name is a schema-based hint, not proof of dataset provenance.
4. Review the data-quality report for missing values, duplicates, invalid numeric values, class distribution, and the synthetic-data notice.
5. Review the mapping table. `equivalent` means an exact required UNSW feature name; `candidate` means a possible similar feature that is deliberately *not* substituted; `missing` means no verified source feature was found.
6. Select the actual ground-truth field under **Ground-truth label column**, if available. Do not choose an identifier or a prediction column.
7. Select an available evaluation mode and, for dataset-specific evaluation, choose a model.
8. Click **Run evaluation**.
9. Review cards, metrics, the held-out-test confusion matrix, and per-class table. Click **Download evaluation report** for supervised results or **Download prediction report** for prediction-only results.
10. Scroll to **Universal evaluation history**. It stores metadata and metrics locally, not raw uploaded records or row-level prediction results.

### Dataset support status

| Dataset type | Identification | Existing UNSW models | Dataset-specific labelled evaluation |
|---|---|---|---|
| UNSW-NB15 with all 42 required features | Tested schema recognition and compatibility gating. | Supported. | Supported. |
| CICIDS2017, CICIDS2018, CSE-CIC-IDS2018 | Recognised from Flow Duration, packet-count, Protocol, and Label-style fields. | Not supported unless all 42 genuinely equivalent UNSW features are supplied. Current CIC fields are only candidates because units/direction/taxonomy are not verified. | Supported when a valid label column exists. |
| NSL-KDD / KDD-style | Recognised from duration, protocol_type, service, flag, and label fields. | Not supported: its schema and status taxonomy are not a complete verified UNSW mapping. | Supported when a valid label column exists. |
| ToN-IoT / BoT-IoT-style | Conservatively identified only when their limited schema signals exist. | Not supported by default. | Supported when a valid label column exists. |
| Custom or AI-generated CSV | Shown as custom/unrecognised unless schema evidence is sufficient. | Only if all 42 exact UNSW features exist. | Supported when a valid label column exists. |

Synthetic/AI-generated data is flagged when the filename or column names indicate it. The app explicitly states that this does not prove real-world detection performance. A CSV alone cannot reliably prove that data is real or synthetic.

### Metrics and sample report shape

For a dataset-specific evaluation, the download includes accuracy, precision, recall, F1, macro F1, weighted F1, class labels, a confusion matrix, and a full per-class classification report. Binary evaluations also include false-positive rate, false-negative rate, and ROC-AUC when the model provides probabilities. Multiclass headline precision/recall/F1 are macro averages.

Example of the report structure (values will differ):

```json
{
  "mode": "dataset_specific_supervised_evaluation",
  "model_name": "random_forest",
  "target_column": "Label",
  "excluded_columns": ["Flow ID", "Label"],
  "split_sizes": {"training": 600, "validation": 200, "testing": 200},
  "metrics": {
    "accuracy": 0.91,
    "macro_f1": 0.86,
    "weighted_f1": 0.91,
    "confusion_matrix": [[...], [...]],
    "classification_report": {"...": "per-class metrics"}
  }
}
```

### Universal-evaluation history

The SQLite database keeps its original `analyses` table untouched. The upgrade adds a `universal_evaluations` table in the same local database, containing filename, identification result, date, mode, model, mapping summary, split sizes, metrics, completion status, and synthetic indicator. It does not store the raw uploaded dataset or row-level universal-evaluation output.

### New project files

```text
app/pages/6_Universal_Dataset_Evaluation.py  Streamlit upload, inspection, mapping, evaluation, charts, downloads
src/universal_dataset.py                     Schema identification, conservative mapping, quality checks, safe evaluation
src/history_manager.py                       Adds compatible universal-evaluation SQLite metadata storage
tests/test_universal_dataset.py              Small fixtures for supported/blocked mappings, metrics, leakage, and history
```

Run all automated tests with:

```powershell
python -m pytest tests -v
```

The implementation test suite includes original application tests plus fixtures for UNSW compatibility, CICIDS mapping, NSL-KDD mapping, custom/synthetic CSV identification, missing labels, limits, binary and multiclass metrics, target/identifier leakage prevention, and the SQLite extension.
