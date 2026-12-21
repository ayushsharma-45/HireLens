# Running and extending HireLens

## Streamlit

Launch `streamlit_app.py` with Python 3.12. Streamlit holds the workspace in the current browser session. Its custom component sends review requests to the same Python functions as the API. The prebuilt `frontend/dist/streamlit.js` includes the six review dialogs. Rebuild both frontends with `npm ci` and `npm run build` in `frontend/` if you edit their React source.

On Community Cloud, `packages.txt` installs Tesseract and language packs. Use environment variables or Streamlit secrets for credentials. Keep private data out of Git. Use the sign-in and database settings in [operations](OPERATIONS.md) before handling real applications. Automation through the ATS endpoints requires the separate API below.

## FastAPI architecture

The local launcher starts one FastAPI process at `127.0.0.1:8000`. React manages session requests, the login form and the review dialogs. The existing screening, upload, progress, evidence, resume and snowfall components render inside a shadow root shared with the optional Streamlit UI. A compatibility launch is `python -m streamlit run app/app.py --server.address localhost`. The React review tools require the primary launcher.

Use a single API process for interactive work. The browser sends a random tab token with each request. Active state including extracted text stays in server memory until Start over, a server restart or about an hour of inactivity. Closing a tab does not force immediate deletion. Uploaded files may remain accessible through browser memory until refresh. Saved screenings and feedback use a separate random key stored locally when the reviewer connects this browser. Deleting site storage loses that browser's access. On shared devices, delete feedback and saved runs before forgetting the browser.

Local saved runs use SQLite under `~/.resume-matcher` by default. Back up the key separately and restrict the directory. The local key sits beside the database, so filesystem access to both defeats this storage protection. A process-local worker drains the saved queue. Background scoring starts after document extraction. There is no fixed resume-count cap in the browser, but memory, request limits, disk and server capacity still apply. The browser automatically sends groups of at most 24 files and roughly 8 MB of binary data at a time. The API requires JSON bodies with a Content-Length under or equal to 16 MiB. Saved screenings commit every 32 resumes. A single run advances sequentially, and additional workers can handle other runs concurrently.

## Docker Compose

From the extracted root, install Docker with Compose v2 and run the commands below. `docker_setup.py` creates a private `.env` with separate keys. It leaves an existing file untouched. Never publish it.

```bash
python docker_setup.py
docker compose config -q
docker compose up --build
```

Open [the local app](http://127.0.0.1:8000). Enter the value of `HIRELENS_API_KEY` from `.env`. Compose starts PostgreSQL, Redis, the API, a Celery worker and one Celery Beat process. The database and queue have no published ports. PostgreSQL and model cache volumes persist across `docker compose down`. Keep the database encryption key for as long as you need the saved data.

Use `docker compose up -d --scale worker=2` to try simultaneous runs. Only a generic work signal goes through Redis. Workers claim database leases. Encrypted inputs and results are stored in PostgreSQL. An expired lease permits another worker to retry, and an obsolete worker cannot commit a result under the old lease. Beat checks for pending work every 30 seconds. A failed run can be resumed from Saved screenings. Avoid multiple Beat instances.

This setup targets a local lab or private pilot. Before team use, provide per-user authentication and authorization, TLS, backups, request limits, file scanning and retention policies suitable for your organization. The primary API's shared key is a single trust boundary. It does not implement organization accounts. Legacy Streamlit OIDC is separate. Never expose the unauthenticated local server on the internet. Run synthetic load tests on your target hardware before accepting large real batches.

## Configuration

| Variable | Purpose |
| --- | --- |
| `HIRELENS_PORT` | Local launcher port, default 8000. |
| `HIRELENS_API_KEY` | Optional locally. Required to use ATS endpoints. Also gates interactive API requests when set. Use a long, random value. |
| `HIRELENS_HOSTS` | Allowed Host header names, comma separated. Specify your own hosts behind a private reverse proxy. |
| `MATCHER_MINILM_DIR` | Local folder for `sentence-transformers/all-MiniLM-L6-v2`. |
| `HIRELENS_CROSS_MODEL` | Local folder or trusted model ID. Default `cross-encoder/ms-marco-MiniLM-L-6-v2`. |
| `HIRELENS_OCR`, `HIRELENS_OCR_LANG`, `HIRELENS_TESSERACT` | OCR enabled unless set to 0, default language eng, optional executable path. |
| `MATCHER_DATA_DIR` | Local SQLite and key directory. |
| `MATCHER_DATABASE_URL`, `MATCHER_DATA_KEY` | PostgreSQL connection and a shared Fernet key. Use the same settings on the API and workers. |
| `MATCHER_CELERY_URL` | Private Redis broker URL. When configured the local processing thread is disabled. |
| `MATCHER_RETENTION_HOURS` | Saved run expiry, default 24. |
| `HIRELENS_FEEDBACK_DAYS` | Reviewer labels and versions each expire after 90 days by default. Delete them early from Reviewer feedback. |
| `HIRELENS_AUTO_EXPERIMENT` | Set to 1 to attempt a new offline model after 25 additional definite labels since the last experiment. Off by default. |

For an offline installation, populate both trusted model folders before disconnecting. Use the environment paths above and `HF_HUB_OFFLINE=1`. Keep the bundled XGBoost and vectorizer files. Do not load pickle files from unknown sources. For Docker, mount model directories and pass the paths to both the API and worker services. Compose only injects variables explicitly listed in the file.

## ATS integration

Open [the API reference](http://127.0.0.1:8000/docs) to test request bodies. Use Authorize with the configured key. The ATS interface takes pre-extracted text and opaque reference IDs. The browser supports PDF and DOCX. This is a generic integration API. No third-party ATS is connected.

Example JSON for `POST /v1/rank` or `POST /v1/runs`

```json
{
  "job": "Required skills: Python, SQL, Docker",
  "resumes": [
    {"id":"cv_101","text":"Built Python pipelines using SQL for 24 stores."},
    {"id":"cv_102","text":"Skills: Python, Docker."}
  ]
}
```

Every request needs `Authorization: Bearer YOUR_KEY`. For example, in the same PowerShell session used to configure `HIRELENS_API_KEY`, run the following with the server already running.

```powershell
$headers = @{ Authorization = "Bearer $env:HIRELENS_API_KEY" }
$body = Get-Content -Raw .\examples\ats.json
Invoke-RestMethod -Uri http://127.0.0.1:8000/v1/rank -Headers $headers -Method Post -ContentType application/json -Body $body
```

- `POST /v1/rank` scores up to 32 records synchronously and returns ranked IDs, mode, selected skills, suggested priorities, remaining suggestions, flags and each evidence level.
- `POST /v1/runs` queues up to 1,000 records in one JSON request. Split larger submissions by size. Each group has its own ranking. Retrieve the run ID from the 202 response.
- `GET /v1/runs/{id}` returns progress or results. `DELETE /v1/runs/{id}` removes the saved run. ATS runs belong to the configured key, separately from browser workspaces.
- `GET /health` reports API availability and the configured queue type. It does not certify database or ML readiness.

## Evidence and model limits

The reviewer confirms extracted requirements before interactive scoring. The matching logic first separates negative claims, then keeps the strongest positive passage per skill. Role-context scoring takes a set of allowlisted terms from each document and intersects it with a set of selected terms. Each matched term's weight enters the context calculation once, even if repeated on ten lines. Other wording can still change semantic similarity.

The timeline interprets month and year spans and counts the union of inclusive months. Year-only ranges are approximate. Ongoing entries stop at the current month. A role counts as relevant when a selected skill is supported by an applied example in that block. An eight-year claim with four dated years generates a verification prompt. The app cannot verify employment or promotions. It can miss unusual date formats, section headings, multi-column layouts, concurrent education or unstated responsibilities. A role that mentions a skill once does not prove continuous use for every month.

The PDF checks inspect text rendering mode, opacity, near-white color and tiny fonts. OCR layers and legitimate headings can trigger review. These flags are separate from ranking. Extracted PDF text can still influence the score. OCR has a time budget of roughly 45 seconds per document and up to 12 seconds per page. The near-duplicate check uses sampled three-word shingles, a 70% threshold, bounded candidate lists and at most 100 reported pairs. Results are approximate. It may miss short or heavily edited documents.

The experiment stores a pseudonymous document ID, a role fingerprint derived from selected skills, stars and other job words, the original score, three numeric features and the label. The trained model uses only coverage, applied fraction and evidence strength. New labels for the same document and role replace the previous label. Needs further review is excluded. Training uses a regularized logistic model with nonnegative feature coefficients and at least 20 definite labels. A whole role with at least four reviews and both classes is held out. Exact duplicate document IDs are removed from training for that split. At least 12 training examples and four per class must remain. Near duplicates can still leak across folds.

The review panel shows a preview score and the latest ten versions. Internal comparison metrics stay outside the recruiter interface. A high score on one small role can be misleading. Feedback can reproduce reviewers' mistakes or biases. Test on additional independent roles and check review outcomes before considering a change. Training never replaces the live ranker. The old XGBoost and vectorizer files are still loaded for compatibility. New jobs use the MiniLM encoder and the evidence ranker in `app/matching.py` with `app/ranking_weights.json` and `app/role_weights.json`. The new ranker has a separate [validation report](evaluation/VALIDATION.md). Reopen saved results under the same release when possible. Finish queued work before switching versions.

## Development and releases

The checked-in `frontend/dist` contains the local React build, so Node is optional for users. To edit the interface, install Node.js 22, run `npm ci` and `npm run build` inside `frontend`, then commit the source and generated assets together. The shared screening controls are in `app/ui.js` and `app/studio.js`. The API serves those directly. Restart the server after changes.

GitHub Actions checks the React build, tests, example scoring and Compose configuration. A version tag starting with v also builds and publishes a container image to the repository owner's GitHub Container Registry. The workflow does not deploy a public site. No credentials belong in the repository. Keep a backup of the previous version before copying files or enabling a release workflow.

