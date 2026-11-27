# GitHub and Streamlit Community Cloud handoff

The user has authorized public release of the project code, synthetic dataset sample and trained model on GitHub and Streamlit Community Cloud. Private information, credentials and unnecessary raw data remain excluded. Nothing has been published or remotely deployed yet; the chosen publishing workflow is VS Code's built-in GitHub support. No separate GitHub integration or GitHub CLI is needed for that workflow. The local Git repository uses branch `main`. Files are staged for review; no author identity, commit, remote, team contribution or public URL is invented. Application layout, theme, saved pipeline and historical model metrics are preserved. Report-cache invalidation was corrected so privacy-safe exports replace older cached tables.

## 1. Complete the remaining publication evidence

Team names/planned roles and synthetic ChatGPT-assisted origin are confirmed. The original generator, dictionary and intentional issue inventory are provided; no external dataset source URL applies. The team confirms academic/educational use with no external third-party dataset licence; a formal public distribution licence has not been selected. Written instructor approval for synthetic dataset use in CDS 4003 is confirmed by the team; date/evidence reference and timing relative to generation are not yet supplied. Public release of code/sample/model is authorized; no formal public licence is assigned. Record remaining milestone evidence and complete genuine real-dataset-search evidence in `docs/dataset_search_evidence_template.md`. Obtain the unchanged CSV from the team; do not run the generator to replace it. Historical generation details remain unverified. No dataset or code licence has been fabricated. Students must write their own report and interpretations and disclose AI coding support.

The publication scan excludes direct identifiers and contacts, but age, state, dates and order attributes remain in the approved sample. Removing direct identifiers is not a proof against reidentification. Confirm rights/privacy before public release. The serialized model should also be reviewed as a derived data artifact.

## 2. Review and verify locally

Run these commands from the repository root:

```bash
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pip check
python scripts/check_deployment.py
python -m pytest -q
streamlit run app/app.py --server.port 8502 --server.address 127.0.0.1
```

For an inference-only environment, install `requirements.txt` instead of `requirements-dev.txt`; the app needs neither private raw data nor notebook/training tools. To rerun the full offline workflow, install `requirements-training.txt`, acquire the original CSV from its owner, run `python main.py`, then `python -m src.ui_data`. Never retrain during Cloud startup.

`requirements.txt` pins the model's Python dependencies, including NumPy, SciPy, scikit-learn and joblib. Do not downgrade or upgrade scikit-learn while keeping the old joblib artifact. `requirements-lock.txt` records the original complete macOS development environment and is not the Cloud dependency file. There is no competing dependency file in `app/`. No `packages.txt` or secrets are required.

Verification files are in `outputs/deployment/`. Linux/Python 3.15 binary-wheel dependency resolution is checked separately from local execution. That resolution check is not a Linux app execution or a completed Cloud deployment. GitHub Actions is prepared to run the runtime checks and regression tests on Ubuntu after a future authorized push; it has not run remotely yet.

## 3. Create your own local commit

Review first:

```bash
git status --short
git diff --cached --stat
git check-ignore data/raw/dirty_ecommerce_250k.csv data/processed/cleaned_anonymized.csv .streamlit/secrets.toml .env
```

The user-confirmed GitHub no-reply email and public author name `BashayerAlshamsi` are now configured locally for this repository. Both effective author and committer identities were verified. Global Git settings were not changed, and the institutional email is not used for this repository’s future commits. The exact no-reply address is kept in local Git configuration rather than repeated in project documentation. Replace the placeholders; they are not actual credentials:

```bash
git config user.name "YOUR REAL NAME"
git config user.email "YOUR GITHUB NO-REPLY EMAIL"
git add .
git commit -m "Prepare e-commerce BI project for deployment"
```

This is one real preparation commit, not evidence that every team member authored the implementation. Each member must make and explain their own genuine subsequent contributions.

## 4. Publish manually using VS Code (authorized)

No publication has occurred yet. Use the existing **DS** repository and **main** branch; it is already initialized. The GitHub CLI and a separate GitHub integration are not required for the chosen workflow. GitHub sign-in for Git operations is built into VS Code.

1. Open **Source Control** using the Activity Bar icon (macOS: Control+Shift+G). Select the **DS** repository if multiple repositories are shown.
2. Expand **Staged Changes** and click files to review their staged contents. The current staged project contains 104 files, approximately 6.73 MB in total before later documentation edits. The largest artifact is `models/best_model.joblib` at 2,209,017 bytes. The CSV included is the anonymized `data/sample_data.csv`; `data/raw/.gitkeep` is only an empty directory placeholder. Neither the raw CSV nor full processed CSV is included.
3. Ensure the confirmed GitHub no-reply identity is configured before committing. In the integrated terminal, `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` should show the intended public name and exact no-reply email. GitHub sign-in and Git commit identity are separate; signing in does not replace an institutional commit email.
4. Enter this message in Source Control:

   ```text
   Initial commit: CDS 4003 e-commerce intelligence project
   ```

5. Select **Commit** to create the local initial commit. Choose the plain Commit action; publishing is the following step. This records the reviewed snapshot, with AI coding assistance disclosed in README. It does not establish completed individual contributions for every team member.
6. Verify locally using `git log -1 --format=fuller` and `git status --short`. Check the author and committer use the no-reply address, and no intended changes remain unstaged/uncommitted.
7. Open the Command Palette (**Command+Shift+P** on macOS) and run **Publish to GitHub**. Sign in to your intended GitHub account using the browser prompt and return to VS Code.
8. Choose **Publish to GitHub public repository** when asked for visibility, with repository name **ecommerce-intelligence** (or another available name you choose). Publishing creates the hosted repository, configures the remote and pushes the committed project. If prompted to select files, include only the reviewed project files; do not include excluded source data or credentials.
9. Open the resulting repository in your browser. Check the code, notebooks, generator, sample, models and outputs are present; raw/full processed data, secrets and environments are absent. Verify the initial commit uses the GitHub no-reply email. Wait for **Actions → Project checks** to pass.
10. Provide the actual repository URL so README can be updated with a verified URL and the Streamlit deployment can use that same repository. No URL is invented in advance.

If you already created an empty GitHub repository separately, use **Git: Add Remote** with its real URL and then push; do not create a duplicate repository using Publish to GitHub.

Official references: [VS Code publish workflow](https://code.visualstudio.com/docs/sourcecontrol/repos-remotes#_publish-to-github), [built-in GitHub sign-in](https://code.visualstudio.com/docs/sourcecontrol/github#_sign-in-to-github-for-git-operations), [GitHub commit email configuration](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address).

## 5. Deploy to Streamlit Community Cloud (authorized; account action required)

1. Sign in at https://share.streamlit.io and connect the approved GitHub account/repository.
2. Select **Create app → Yup, I have an app**.
3. Enter repository **YOUR_USERNAME/ecommerce-intelligence**, branch **main**, entrypoint **app/app.py**.
4. Open **Advanced settings**. Explicitly choose **Python 3.15** to match the locally tested model environment. The Cloud default may differ. Do not rely on `runtime.txt`; the version is selected in the Cloud UI. If Python 3.15 is unavailable, stop and validate another environment/model combination before deploying; do not silently change pins or reuse a model with a different sklearn version.
5. Leave secrets empty. The app requires no API keys and no private source CSV.
6. Using the authorization already given, select **Deploy** and inspect build logs. The root `requirements.txt` supplies the runtime dependencies; all model/figure/summary files are read from that same repository.
7. Test all seven pages, filters, downloads, dependent product choices, Predict/Reset and out-of-training-period warnings at the actual public URL. Confirm sample statistics remain labeled and distinct from full-data references.
8. Record the working GitHub and public app URLs in README and the students' own report, and obtain milestone 5 approval. Do not claim completion until that URL works.

## Technical references checked

- [Streamlit dependency placement and environment selection](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [Cloud deployment fields and Python Advanced settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [scikit-learn persistence and environment compatibility](https://scikit-learn.org/stable/model_persistence.html)
- [GitHub ordinary-file size limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
