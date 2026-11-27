# Published deployment and final VS Code update guide

## Published endpoints

- GitHub: https://github.com/BashayerAlshamsi/ecommerce-intelligence
- Streamlit: https://cds4003-ecommerce-intelligence.streamlit.app/
- Repository branch: `main`
- Application entrypoint: `app/app.py`
- Original saved-model environment: Python 3.15; retain the pinned runtime requirements.

The user has published both endpoints. The repository is independently public, its checked artifact blobs match the local model/sample/generator, and GitHub Actions passed for the initial commit `71c8301`. The latest online application check and its exact scope are recorded in `outputs/online_review/application.json`; do not infer untested controls from a successful page load. Current link/status edits are local until pushed.

## What this update changes

README and About Project receive the confirmed public URLs and published status. The old local-preview status labels are corrected without changing layout, colors, navigation or chart design. Live verification found a Reset display bug: deleting widget keys cleared the estimate while retaining an old visible quantity. Explicit default-state assignments fix it, and the updated local real-browser check verifies the reset quantity. The existing public version remains affected until this fix is pushed/rebuilt. The original CSV, notebooks, fitted preprocessing/model pipeline, metadata, historical scores and prediction transformations are preserved. Technical rubric evidence and remaining student-only requirements are documented in `docs/student_review_checklist.md`.

No credentials or private account correspondence belong in this update. Keep raw/full processed datasets excluded. Public code/sample/model release is user-authorized; a formal public distribution licence is still not selected. Written instructor approval for synthetic use is team-confirmed; references/dates, prior timing, other milestones and genuine dataset-search evidence remain student-supplied facts.

## Review and commit the final updates in VS Code

1. Open the **DS** repository on branch **main** and select **Source Control**.
2. Click each changed/staged file to review. Expected changes concern the public links, About/status text, deployment checks and rubric documentation. Do not include raw data, `.env`, `.streamlit/secrets.toml`, environments, logs or screenshots.
3. In the integrated terminal, optionally repeat the checks:

   ```bash
   source .venv/bin/activate
   python scripts/check_deployment.py
   python -m pytest -q
   git diff --cached --check
   git var GIT_AUTHOR_IDENT
   git var GIT_COMMITTER_IDENT
   ```

   Both identities should use your confirmed GitHub no-reply email. The private institutional email must not appear in the new commit. The exact no-reply address is already configured locally and is not repeated in source documentation.
4. Stage the reviewed changed files if any are still under **Changes**. Enter:

   ```text
   Update public project links, deployment status and rubric checklist
   ```

5. Click the plain **Commit** action. This creates a local follow-up commit; do not amend or rewrite the existing initial commit.
6. Use **Source Control → … → Push** (or Command Palette → **Git: Push**). The existing `origin` points to this GitHub repository, so **Publish to GitHub** is not needed again. Authenticate with VS Code's browser prompt if asked.
7. Verify the new commit appears on GitHub and **Actions → Project checks** completes successfully. No force push is needed.
8. Streamlit Community Cloud can rebuild when the repository updates. Wait for the owner build/reload status, then hard-refresh the app and open **About Project**. Confirm both links and the published status appear.
9. Repeat Predict/Reset, a category-dependent product choice, dashboard filters and a download at the public URL. To repeat the optional automated public check from a configured development machine:

   ```bash
   PLAYWRIGHT_BROWSERS_PATH=/tmp/cds-playwright python tests/browser_live_review.py
   ```

   Playwright/Chromium is development-only. Never put browser authentication cookies or tokens into repository files.

## Local reproduction and future rebuilds

For saved-model inference, `pip install -r requirements.txt` is sufficient. Full offline workflow tools are in `requirements-training.txt`; development/browser tests are in `requirements-dev.txt`. The old `requirements-lock.txt` is an archive of the full original macOS environment, not a Cloud dependency file.

```bash
python main.py --data data/raw/dirty_ecommerce_250k.csv
python -m src.ui_data
streamlit run app/app.py --server.port 8502 --server.address 127.0.0.1
```

Run full training only if intentionally rebuilding the model with the unchanged source CSV. Do not retrain to update links/status, and do not run the generator to replace the retained dataset. Do not change scikit-learn versions while keeping an unvalidated joblib artifact.

## Source references

- [VS Code push workflow](https://code.visualstudio.com/docs/sourcecontrol/repos-remotes#_push-pull-and-sync)
- [Cloud deployment and environment settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [Cloud editing/rebuilding](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/edit-your-app)
- Official rubric: supplied `CDS4003_Student_Project_202610.docx`; see the evidence checklist rather than treating this technical review as academic report prose.
