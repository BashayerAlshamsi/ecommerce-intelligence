# CDS 4003 official-rubric technical review

Reference: the supplied **CDS4003_Student_Project_202610.docx**, seven group stages and Mastering descriptors. This is an evidence checklist, not a group report, an academic interpretation, a mark prediction or instructor sign-off. The group rubric totals 30 marks; the independent individual assessment totals 70 marks.

Published repository: https://github.com/BashayerAlshamsi/ecommerce-intelligence

Published application: https://cds4003-ecommerce-intelligence.streamlit.app/

Latest public checks: `outputs/online_review/repository.json` and `outputs/online_review/application.json`. Updated About links/status are local edits until the final commit is pushed and the Cloud app reloads.

| Group criterion | Marks | Technical evidence | Remaining student evidence / action |
|---|---:|---|---|
| Business problem formulation | 3 | Pre-pricing regression task, explicit target and excluded leakage fields; working prediction workflow | Write your own business context, SMART objectives, stakeholder value and acceptable-error threshold. Supply milestone 1 approval. |
| Data collection and justification | 3 | Actual 250,000 × 24 source schema; confirmed synthetic origin; original generator, dictionary, intentional issues and read-only consistency report | Provide genuine prior real-dataset search/rejection evidence. Written synthetic-use approval is team-confirmed, but date/reference and approval timing are not supplied. Confirm remaining milestone 2 evidence and field relevance. No third-party dataset licence applies; public code/sample/model release is authorized, while a formal public licence remains unselected. |
| Data understanding and cleaning | 4.5 | Before/after reports, affected-rule counts, duplicate removal, invalid/mixed-format checks, contradiction/outlier flags, preserved source hash, training-only learned imputation | Review flagged contradictions/outliers and explain decisions in your own words. Flagging retained records is not proof that every source issue was corrected. Complete milestone 3 evidence. |
| EDA and feature engineering | 4.5 | Descriptive summaries and category/state/channel/payment/status/time/age/relationship charts; month, weekday, weekend and age-group features; validation ablation | Write your own findings and business interpretation. Engineered features did not improve Linear Regression validation RMSE (about 899.75 without vs 899.79 with); do not claim an improvement. |
| Model selection and development | 6 | Dummy baseline, Linear Regression, Decision Tree and Random Forest; six validation rows including tuned models; chronological train/validation/test separation; saved complete preprocessing/model pipeline | Explain model suitability, comparisons, limits and selection in your own words. Confirm pre-pricing input availability and milestone 4 approval. |
| Hyperparameter tuning and evaluation | 4.5 | Limited tree/forest grids, three time-aware CV folds, before/after validation scores, MAE/MSE/RMSE/R², held-out results, residuals, global importance and subgroup errors | Supply your own trade-off/error interpretation and business recommendations. Existing test MAE is about $357.71, RMSE $895.67 and R² 0.276. New boosting results are development-only; the saved model was not replaced or retested to select a winner. |
| Streamlit deployment | 4.5 | Public repository and app links; seven-page UI, saved-model inference, validation/warnings, dependent product choices, global importance and clearly labeled sample/full-data scopes | Review the exact online test results and any limitations. Push the final About/README updates and the browser-verified Reset-state fix; the existing public Reset display issue is documented in the online report. In the Cloud owner settings confirm this same repository, branch `main` and entrypoint `app/app.py`. Obtain milestone 5 approval. |

## Repository and reproducibility checks

- The published repository was independently accessible without authentication. The published model, metadata, anonymized sample and generator matched local checked artifacts. The initial published GitHub Actions workflow passed; rerun/check Actions after the final push.
- Raw/full processed datasets, credentials, environments, logs and direct customer identifiers are excluded from the published tree checked. The model is about 2.21 MB, below the ordinary GitHub file limit. The empty `data/raw/.gitkeep` is a directory placeholder, not the raw CSV.
- Full training requires the team's unchanged source CSV; it is not replaced by the 10,000-row deployment sample. The generator is provenance evidence and was not run during verification. Default seed 42 is a script default, not independently verified historical generation metadata.
- The original notebooks and fitted pipeline are preserved. All 33 current local regression tests pass, and the updated local browser check passes. Tests cover every page, dependent inputs, actual saved-model predictions, filtering, reset controls, warning/invalid-input behavior, privacy, provenance and public-link rendering.
- The repository's currently observed history has one commit by `BashayerAlshamsi`. The rubric requires regular genuine contributions from every member. Shaikha and Thamna must make their own real contributions/commits and retain their evidence. Planned roles do not establish completed contributions; do not fabricate history.
- Formal public licence selection, genuine dataset-search evidence, approval references/dates/timing and any other unconfirmed facts remain explicit pending items. Public release authorization is confirmed; it is not a claim that all milestones have been approved.

## Student-written submissions remain separate

- Put the verified GitHub and live app links on the first page of the group report. Students write their own seven-stage explanations, dataset justification, interpretations and references.
- Each member independently writes Part A (2,000–3,000 words), Part B (500–800 words) and Part C (at least 300 words), including genuine contribution evidence.
- Declare ChatGPT-assisted generator coding and Codex-assisted coding/debugging/technical validation in README and the students' own report. Do not submit AI-written academic explanations or reflections. Review the code so you can explain and defend your work orally.
