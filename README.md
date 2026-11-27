# E-Commerce Intelligence and Order Value Prediction

CDS 4003 technical implementation. Student-authored business justification and academic reports are not included.

## Business task and review
Estimate recorded `order_total_usd` before final pricing to support preliminary order planning. Product, quantity, category, state, sales channel, customer age and order date are proposed inputs. Confirm their availability and lawful use with the stakeholder before operational use. Final price, discounts, shipping costs, payment/order statuses, shipping dates, contacts and identifiers are excluded from predictors. This is recorded gross value, not realized revenue. No accuracy or business usefulness guarantee is made.

### Team and planned responsibilities

These are planned responsibilities, not a statement of completed contributions. Actual contributions must be supported by each member's own work and evidence.

**Bashayer Eid Alshamsi – Project Lead & Machine Learning Developer**

- Business problem formulation
- Machine learning development
- Model selection and comparison
- Hyperparameter tuning
- Python script development
- Streamlit application development
- GitHub repository management
- Public website deployment

**Shaikha Ebraheem Alzaabi – Data Science & Analytics Lead**

- Dataset selection
- Data understanding
- Data quality assessment
- Data cleaning and preparation
- Feature engineering
- Exploratory data analysis
- Jupyter Notebook development
- Model evaluation
- Application testing and validation

**Thamna Mohamed Almenhali – Data Analysis & Documentation Support**

- Basic descriptive statistics
- Supporting data visualizations
- Data dictionary preparation
- Documentation organization and formatting

### Dataset, approvals and publication details

- Student-authored SMART objectives / success threshold / stakeholder: **TO COMPLETE**
- Dataset origin: **Synthetic, generated using ChatGPT-assisted Python code** (confirmed by the team).
- External dataset source URL: **Not applicable; no external dataset source**.
- Original generation script: [scripts/generate_dirty_ecommerce.py](scripts/generate_dirty_ecommerce.py) (supplied by the team).
- Dataset content: **Simulated e-commerce records; no real customer information used**, as confirmed by the team.
- Intended use: **Academic and educational**, for the CDS 4003 project.
- External third-party dataset licence: **None**; the dataset is synthetically generated.
- Formal public distribution licence: **Not yet selected**.
- Public release: **AUTHORIZED BY THE USER** for the project code, synthetic dataset sample and trained model on GitHub and Streamlit Community Cloud. Private information, credentials and unnecessary raw data remain excluded.
- Historical generation date, command, seed and package versions: **NOT YET CONFIRMED**; script defaults are documented separately.
- Search and rejected candidate evidence: [template](docs/dataset_search_evidence_template.md)
- Synthetic dataset details: [provenance and consistency checks](docs/dataset_provenance.md); [intentional quality issues](docs/intentional_quality_issues.md).
- Written instructor approval to use the synthetic dataset for CDS 4003: **CONFIRMED BY THE TEAM**.
- Approval date / evidence reference: **NOT YET PROVIDED**; timing relative to generation has not been confirmed.
- Milestone approvals: **STUDENTS TO ATTACH**
- GitHub repository: [BashayerAlshamsi/ecommerce-intelligence](https://github.com/BashayerAlshamsi/ecommerce-intelligence).
- Live Streamlit application: [CDS 4003 E-commerce Intelligence](https://cds4003-ecommerce-intelligence.streamlit.app/).
- Deployment status: **Published** on GitHub and Streamlit Community Cloud. All seven public pages and a saved-model prediction were verified. The live Reset control exposed a stale quantity display; its fix and the new About links pass local browser checks and remain pending the final push/rebuild. See [public checks](outputs/online_review/application.json) and [updated local browser checks](outputs/ui_review/application.json).

## Setup and execution
The existing saved model was produced and tested with **Python 3.15.0**. Select **Python 3.15** explicitly in Streamlit Community Cloud Advanced settings. Runtime versions are pinned in `requirements.txt`, including scikit-learn, NumPy, SciPy and joblib. `requirements-training.txt` adds offline notebook/EDA tools, and `requirements-dev.txt` adds tests/browser tooling. `requirements-lock.txt` is an archive of the original full macOS development environment, not a Cloud lockfile.

To run the saved app without the private CSV:

```bash
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/check_deployment.py
streamlit run app/app.py --server.port 8502 --server.address 127.0.0.1
```

For the full offline workflow and regression tests:

```bash
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
# Obtain the existing synthetic CSV from the team; no external source URL applies.
# Keep that CSV unchanged; do not run the generator to replace it.
# Place it at data/raw/dirty_ecommerce_250k.csv, or supply --data /path/to/file.csv.
python main.py
python -m src.ui_data
python -m pytest -q
jupyter notebook
streamlit run app/app.py
```

`python main.py --quick` is a separately labeled smoke workflow and overwrites model artifacts with quick-test artifacts; rerun the default command before submission. The app loads the saved pipeline and never trains at startup. Notebooks 01–03 reproduce preparation/EDA; 04–05 review actual saved training outputs. The complete root notebook runs all technical stages including full training once. Execute that notebook before 04–05 when working only through notebooks.

## Actual full-data results
Source: **250,000 rows × 24 columns**. Cleaned: **248,000 rows**. Exact duplicates removed: **2,000**. Source SHA-256: `0a8fdf5aabab5187c4e1f481ef708f3cec78f8af2b7f835c001b0a9d2a7611ef`. Original CSV is unchanged; a local copy is ignored by Git. Targets are neither imputed nor recalculated. Positive outliers and inconsistent recorded totals are retained with audit flags.

Selected by validation RMSE: **Random Forest tuned**. Final pipeline refitted on training + validation; test evaluated only after selection. Chronological whole-day train / validation / test counts: **154,724 / 38,679 / 48,588**. Date boundaries preserve whole days, so percentages are approximate. Missing-target/date exclusions: **6,009**.

| Held-out test metric | Actual value |
|---|---:|
| MAE (USD) | 357.71 |
| MSE (USD²) | 802220.35 |
| RMSE (USD) | 895.67 |
| R² | 0.2759 |

Scores are limited; these errors are material for individual order planning. No confidence percentages are provided. Students must determine acceptable error with stakeholders. All candidate validation metrics, tuning trials and feature ablation are in outputs/metrics/. Test subgroup MAE and global permutation importance are provided. Parameter tuning uses three time-aware folds with limited tree/forest grids. Imputation and encoding are fitted inside every fold. The supplied generator confirms US month/day/year slash dates, day/month/year hyphen dates, ISO year-month-day and year/month/day formats. Prediction-time input availability still requires stakeholder confirmation.

## Repository map

```text
app/app.py                         seven-page Streamlit app
main.py                            full pipeline / optional quick mode
src/                               shared inspection, cleaning, features, modeling, evaluation, EDA
notebooks/01_data_understanding.ipynb
notebooks/02_data_preparation.ipynb
notebooks/03_eda_feature_engineering.ipynb
notebooks/04_model_development.ipynb
notebooks/05_model_tuning_evaluation.ipynb
Data_Science_Final_Project.ipynb     complete reproducible technical workflow
data/raw/                          private original CSV copy (ignored)
data/processed/                    full anonymized cleaned data (ignored)
data/sample_data.csv               anonymized 10,000-row deployment sample
models/best_model.joblib            full fitted preprocessing/model pipeline
models/model_metadata.json         schema, categories, metrics, parameters, versions
outputs/figures/                    EDA and test diagnostic plots
outputs/metrics/                    computed numerical results
outputs/data_quality/               audits and affected rule counts
docs/                              dictionary, student checklists, evidence and deployment preparation
tests/                             cleaning, schema, prediction, UI and deployment tests
scripts/check_deployment.py         required-files, privacy, sizes and model preflight
scripts/generate_dirty_ecommerce.py original team-supplied synthetic generator (not run during checks)
scripts/verify_synthetic_dataset.py read-only generator/CSV consistency checks
.github/workflows/checks.yml        Ubuntu/Python 3.15 checks (passed for initial published commit)
.streamlit/config.toml             navy/blue/white theme
```

The dashboard explicitly reports a filtered anonymized sample. Full-data EDA and summaries are separate. The customer KPI is an unfiltered aggregate computed locally; persistent customer identifiers, emails, telephone numbers, city and postal codes are excluded from deployment data. Do not expose raw data or notebook outputs containing private records.

## Deployment and remaining requirements
The public repository is [BashayerAlshamsi/ecommerce-intelligence](https://github.com/BashayerAlshamsi/ecommerce-intelligence), and the application is [live on Streamlit Community Cloud](https://cds4003-ecommerce-intelligence.streamlit.app/). The repository uses `main`, with `app/app.py` as the app entrypoint. The published model, metadata, sample and generator match the checked local artifacts. GitHub Actions passed on the initial published commit `71c8301`. See [repository verification](outputs/online_review/repository.json), [application verification](outputs/online_review/application.json), and the [official-rubric technical checklist](docs/student_review_checklist.md).

The published snapshot’s Reset button cleared the estimate but could retain an old quantity in the browser. The local fix explicitly resets widget state; it passes real-browser quantity/reset checks without changing the model or design. Recheck it online after the final push.

The original model environment is Python 3.15; dependencies remain pinned and no model was retrained during deployment verification. Follow [VS Code update/push instructions](docs/deployment.md) to publish these final documentation/About-page edits. They are local changes until committed and pushed, after which Community Cloud can rebuild from the same repository. Existing historical verification files are retained as snapshots; the latest public checks are under `outputs/online_review/`.

The team confirmed that the dataset is synthetic and supplied its original ChatGPT-assisted Python generator. Obtain the existing CSV from the team and verify the SHA-256 above; there is no external dataset source URL. The generator is retained as provenance evidence and was not executed to replace or regenerate the dataset. Static source inspection and read-only CSV checks found matching schema, row count, duplicate construction, product catalogue, valid date range and injected-value types. These establish structural consistency, not the historical seed or byte-identical reproduction. See [the verification report](outputs/data_quality/generator_consistency.json). Academic/educational use is confirmed; no external third-party dataset licence applies, and no formal public distribution licence has been selected. Written instructor approval for synthetic dataset use in CDS 4003 is confirmed by the team. Public release of code, the synthetic sample and trained model is authorized. Genuine dataset-search evidence remains pending; approval date/evidence and timing relative to generation have not been provided.

## References
- [scikit-learn common pitfalls and leakage prevention](https://scikit-learn.org/stable/common_pitfalls.html)
- [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud)
- [GitHub file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

## AI coding disclosure
The team confirms that the synthetic data was generated using ChatGPT-assisted Python code in `scripts/generate_dirty_ecommerce.py`. Codex assisted with project code generation, debugging, notebooks, UI implementation and technical validation. See [coding activity log](docs/AI_CODING_LOG.md). Students must review and understand all code and declare this usage in their own report. Team members must write their own group report, individual assessment, interpretations, reflections and contribution statements and provide real evidence of their work.

## Updated BI interface · local port 8502

The seven-page application now uses a responsive navy, white and light-blue design, icon navigation, readable full titles/model names, formatted evaluation cards, interactive charts and horizontal global feature-importance bars. Home actions open the dashboard and prediction workspace. All original quality, EDA, model comparison, tuning, subgroup error, prediction and student-review functions remain available across tabs and expanders.

```bash
source .venv/bin/activate
# Refresh these small anonymous UI artifacts after changing the data or retraining:
python -m src.ui_data
streamlit run app/app.py --server.port 8502 --server.address 127.0.0.1
```

Open **http://127.0.0.1:8502** for local checks, or use the [published Streamlit application](https://cds4003-ecommerce-intelligence.streamlit.app/).

The dashboard separates filtered **10,000-row sample** KPIs/charts from **unfiltered full-cleaned-dataset** reference cards. Missing order values are omitted from monetary sums/means; the count of valid monetary values is shown. Undated records have an explicit include/exclude control. Filters do not alter the full-data reference cards. Downloads contain anonymized data only.

Product Name choices update immediately with Product Category. Because all 28 product names have conflicting category labels in the supplied data, the dropdown uses a documented **dominant association**, not every observed pair. Associations are computed only from the model development period (at least 90% agreement and 500 supporting records per product). Counts and conflicts appear on Data Quality and in `outputs/data_quality/product_category_mapping.csv`. The subsequently supplied original generator independently confirms all 28 of these product/category catalogue choices. The deployed mapping and model training labels were not modified. Quantity/age inputs have numerical bounds, mismatched categories are rejected, stale predictions are cleared on edits, and dates/quantities outside fitted-data coverage produce warnings.

### Additional model investigation

Run `python -m src.model_investigation` to reproduce separate development-only experiments. It skips historical test rows before reading predictors/targets, uses the original chronological train/validation boundaries and existing predictors, and refits preprocessing within chronological CV folds. It never overwrites the saved model or historical test outputs.

The best new candidate, **HistGradientBoosting flexible**, achieved validation RMSE **$871.25** and MAE **$347.36**, compared with the active Random Forest's validation RMSE **$874.94** and MAE **$354.92**. The RMSE change is about **0.42%**, a small development improvement. Its three-fold training CV RMSE is **$875.59**. Extra Trees and Ridge were also tested. This is not evidence of improved test performance: the original saved model and its test results remain unchanged. A fresh future holdout is needed before claiming improved generalization or replacing the active model. Full results and parameters are in `outputs/metrics/model_investigation.csv` and `.json`.

### UI validation

Run `python -m pytest -q` for regression checks covering every page, all dashboard filters, empty states, reset/navigation controls, all 28 product choices with real saved-model predictions, category mismatches, date/quantity warnings, invalid numerical inputs and preservation of the original dataset/notebooks/model artifacts. Optional browser checks in `tests/browser_ui_review.py` require Playwright plus Chromium and a running server on port 8502. Playwright is a development-only tool and is not needed to run the app. Screenshots and browser/download checks are saved under `outputs/ui_review/`.


## GitHub / Cloud readiness

See [the exact handoff steps](docs/deployment.md) and [machine-readable preflight](outputs/deployment/preflight.json). Git ignores raw/full processed data, secrets, credential files, virtual environments, logs and browser screenshots. The descriptive-statistics export has been sanitized to omit identifier/contact columns, and its generating code now applies the same rule. Notebook outputs and candidate public text/CSV files are scanned without printing customer values. Sample records retain age/state/date and order attributes; source-owner rights/privacy review is still required before release.

The app requires `data/sample_data.csv`, the saved `models/` artifacts, `outputs/metrics/ui_context.json`, quality/mapping evidence, metrics and figures. These are included in the locally prepared repository. Neither the original CSV nor full processed data is required to run the saved app or its regression suite. Application design, styling, configuration, saved model and historical metrics are preserved. The report cache now invalidates when an artifact changes, so corrected privacy-safe summaries replace older cached results. Identifier/contact columns were removed from the descriptive summary and its export code.

GitHub publication and Streamlit deployment are complete as reported by the team; independent online verification and its exact scope are recorded above. Team names and planned roles, synthetic origin, absence of an external source URL and the original generator are now confirmed. Academic/educational use and the absence of a third-party dataset licence are confirmed. A formal public distribution licence has not been selected. Written instructor approval for using the synthetic dataset in CDS 4003 is confirmed by the team. Public release of code, the synthetic sample and trained model is authorized. Other milestone approvals, historical generation details and genuine real-dataset-search evidence remain pending; the written approval document/reference and date have not been supplied. Academic explanations remain for students to write. No licence, approval, remote URL or completed contribution evidence is invented.
