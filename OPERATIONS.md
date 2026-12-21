# Scoring details and Streamlit operations

Use `python -m streamlit run streamlit_app.py` from the repository root. The authentication settings below apply to Streamlit. For the separate FastAPI service, see [DEPLOYMENT.md](DEPLOYMENT.md).

[Current scoring and validation](evaluation/VALIDATION.md) cover new screenings. The formula below describes the older app and is retained for comparison.

## Original base score

Each selected skill receives its strongest positive passage. A denial overrides list-only credit. An applied example that conflicts with a denial is flagged. Repeated lists are collapsed, and a skill without evidence adds no text to the similarity models. Evidence strength averages the values 0, 0.20, 0.80 and 1.00 across selected skills.

```text
base = 0.32 × MiniLM + 0.12 × TF-IDF + 0.10 × XGBoost
     + 0.16 × skill coverage + 0.30 × evidence strength
score = base × (0.55 + 0.45 × applied skills / max(1, credited skills))
```

The previous release blended this score with role context as described in evaluation/README.md. Keep app/role_weights.json in the deployment. Restart the app and background workers together after finishing any existing queues. Previously saved reports retain their previous scores.

The existing XGBoost model takes TF-IDF similarity and skill overlap. The displayed match is a review aid. The weights are engineering choices and have not been validated on hiring outcomes. Do not use these percentages for automatic rejection. In particular, applied-example rules can undercount language skills and short resumes. Check the original evidence and permit correction.

## Large pools and saved runs

There is no application-level maximum count of resumes in a ranking. PDF and DOCX uploads are limited to 8 MB each. Word resumes use a continuous text view with up to 180,000 characters. Each PDF must be at most 8 MB, 60 pages and 180,000 extracted characters. Image-only PDFs need OCR first. Each role supports 80 selected skills. Duplicate extracted text and invalid files are reported. The browser transfers groups of up to 24 files or about 8 MB, and the server scores up to 32 at a time. Browser memory, server RAM, storage, proxy limits and timeouts still matter. The complete ranking still takes memory.

Normal foreground work is per session. To keep a batch running after closing the tab, upload the documents in **Candidate ranking**, review the skills, then choose **Run in background**. Select **Connect this browser** for local testing and **Queue screening**. The history supports progress, stop, resume, open and delete. A stop takes effect at a group boundary. Failed workers can be reclaimed after the six-minute lease expires. An active worker is required for progress and expiry cleanup.

Queued inputs and results are encrypted, including the extracted resume text and filenames. Original PDF and DOCX files and the full pasted JD are excluded. Reopening a run replaces the current session. The default expiry is 24 hours from queueing. Expired runs are hidden immediately and removed when a worker next checks the database. Resetting the current session leaves saved runs intact.

**Viewing resumes.** During an upload session, the browser keeps references to local files. Opening a resume transfers just the selected file to the server for verification and page rendering. The app keeps at most one open PDF in the reader's session memory, releases that reference on close or navigation and never writes the PDF to a saved run. New queued runs store the candidate number and a file fingerprint with the encrypted document data. Reopened runs initially use extracted text. Legacy runs verify reattachments by extracted page text alone, so visually different PDFs with identical text may both pass that older check.

Filenames and evidence are visible to reviewers, including on older saved runs. Restrict access to the browser, server and exported files.

Local mode stores a random access key in browser storage and an encryption key next to the SQLite database in the user's `.resume-matcher` directory. Anyone using that browser profile can reopen its runs. Clearing browser storage loses access. Do not expose this mode on a shared public deployment with real resumes.

## Team setup for Streamlit

Use a managed environment with authenticated access, HTTPS and a persistent worker. These are server environment variables. Do not commit credentials.

| Variable | Use |
|---|---|
| `MATCHER_AUTH` | Default `device`. Set `oidc` for organizational sign-in. |
| `MATCHER_ALLOWED_EMAILS` | Comma-separated allowlist for OIDC. A verified email and subject ID are required. |
| `MATCHER_DATABASE_URL` | PostgreSQL connection string. Leave unset to use SQLite. |
| `MATCHER_DATA_DIR` | Override the local database and key directory. |
| `MATCHER_DATA_KEY` | A shared, secret Fernet key, required for PostgreSQL. All app and worker copies must use the same value. |
| `MATCHER_EXTERNAL_WORKER` | Set to `1` on the web process to use a dedicated worker. Otherwise an in-process thread starts when saved runs are opened. |
| `MATCHER_RETENTION_HOURS` | Positive integer. Default 24. |

For OIDC, copy `.streamlit/secrets.example.toml` to `.streamlit/secrets.toml` on the server, fill in the provider details and register the exact redirect URI ending in `/oauth2callback`. Configure the provider to return verified email and subject claims. Keep the cookie secret separate from the encryption key. Generate an encryption key once in a trusted terminal and save it in the deployment's secret manager.

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Start each external worker with `python app/worker.py` from the project directory. Use the same models, database, key and retention settings as the app. Give the database account permission to create the two matcher tables and their indexes on first boot. Restrict access to the server, database, local exports, logs and backups. OIDC and PostgreSQL settings require your own infrastructure. Test sign-in and access isolation before using real data. Review retention, privacy requirements and human oversight with your organization. The app is a prototype and does not include a production compliance certification or an organizational audit system.

## Optional public repository lookup

GitHub lookup starts in the browser. On a connection failure, rate limit or temporary outage, the app can retry from the server. Only the confirmed username is sent to GitHub. Lookup reads up to 100 recent public repositories and excludes forks. An optional `GITHUB_TOKEN` can be set on the server. When both connections are blocked, use the link on the candidate's GitHub page in the app to save the public repository JSON on a connected device and import it. Imported results are unverified. These signals do not establish authorship.

## Test, update and roll back

From the extracted project folder in an activated Python environment, run these commands.

```powershell
python -m unittest discover -s tests -v
python verify.py
```

The offline suite exercises the app, auth checks, queues, PDF handling, progress, fallback and candidate review. The second command requires all three models and checks 16 fictional resume/JD pairs plus a reflowed resume. Use `python verify.py --csv observed.csv` to create a new report.

Test the extracted build separately first. Back up local changes, create a feature branch from your working branch and copy the full `app` folder, `models`, `tests`, `examples`, `requirements.txt`, `verify.py` and the launcher. Merge the ignore rules and Streamlit settings with your current ones. Preserve existing secrets locally. Include `streamlit_app.py`, `packages.txt` and `frontend/` with its prebuilt `dist/streamlit.js`. The entry point is `streamlit_app.py` at the repository root.

Inspect `git status` and the diff. Stage only intended project files and keep secrets, private PDFs, databases, exported reviews and virtual environments out of Git. Push the feature branch when ready, test and merge it into the branch used by Streamlit. If it fails before merging, return to the previous branch. After a merge, revert the change through a reviewed revert commit. Keep the last known working version until both local and deployed checks pass.
