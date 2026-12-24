# HireLens release checks

The work-area update passed 98 automated tests and all 16 fictional resume and job comparisons on Linux with Python 3.12. A local Streamlit browser run covered sample ranking, must-haves, filtering, comparison, related areas, a simulated skill example, a DOCX job description, a PDF resume and reviewer feedback.

See [ranking checks](evaluation/VALIDATION.md) for the public benchmark and its limits. The figures below describe earlier releases.

## Previous release

Tested locally on Linux with Python 3.12, CPU inference, the bundled React build and cached transformer files. All examples use fictional candidates.

| Check | Result |
| --- | --- |
| Python | 88 tests passed. Checks cover the earlier features and 10 additional cases for ranking, stars, label integrity and UI text. |
| Example documents | All 16 expected skill sets matched. The alternate PDF line breaks caused zero score drift at the reported precision. |
| Browser | The local FastAPI app passed sample ranking, star toggles, filtering, candidate details, comparison, a second look, duplicate checks, feedback, a what-if example, PDF and DOCX uploads, reset and a phone-width view. |
| Saved screening | Scanned job description, mixed Word and PDF resumes, background processing, reopening, overlapping employment and Word preview passed. |
| Reviewer tool | Prepared and read a private test worksheet using fictional documents. Artificial test labels are excluded from all performance results. |
| Ranking quality | Read the [independent data report](evaluation/VALIDATION.md) before making any claims. |

Windows, hosted deployment, live GitHub lookup, Docker, distributed workers and CI were not verified on this build. First-run downloads require a network connection unless you have installed the models locally.

## Historical checks for the previous build

Tests ran on Linux with Python 3.12, CPU PyTorch 2.6 and local copies of both transformer models.

| Check | Result |
| --- | --- |
| Fresh virtual environment and pip check | Passed |
| Python tests | 78 passed, including 14 new checks |
| Fictional resume kit | All 16 resume and JD comparisons matched expected skill sets. Alternate PDF layout changed the score by 0.0 points. |
| Browser | Desktop sample ranking, cross-encoder preview, comparison explanation, duplicate check, audit, what-if, DOCX JD, PDF upload, reviewer feedback and reset passed. The what-if panel also fit a 390-pixel viewport. |
| Saved-run browser test | Scanned JD, mixed Word and PDF uploads, background queue, reopening, overlap checks and Word viewer passed. |
| Distributed processing | A live local PostgreSQL, Redis and Celery worker completed a synthetic ATS run of 65 records in hybrid mode across three chunks. Retrieval and deletion passed. |
| Existing labeled benchmark | 66 jobs, 660 pairs. Precision@5 was 58.03% for the default and 56.82% for the optional cross-encoder ordering. See [the full comparison](evaluation/results/rerank.json). |

These checks do not establish production capacity or hiring outcomes. Windows, Docker Engine, GitHub Actions, hosted deployment and a live GitHub user lookup were not separately verified for this release. Public profile behavior has automated tests using controlled responses. OCR has been exercised with English scans. Other languages have selected vocabulary tests only.

## Earlier Resume Matcher checks

### Previous ranking release

64 unit tests passed. The 16 fictional resume comparisons retained their expected skill sets. The alternate PDF layout had zero score drift. Browser checks covered mixed DOCX/PDF files, removing a context term, ranking, individual score explanation and both document viewers. The updated evaluation reproduced 58.03% Precision@5 on the existing test split.

### Earlier build checks


The HR edition keeps the original TF-IDF and XGBoost files and the hybrid scoring formula. Its tests ran on Python 3.12 and Linux with MiniLM available locally.

| Check | Result |
|---|---|
| Automated tests | 60 passed, covering Word parsing, candidate numbering, page navigation, attachment verification, evaluation metrics, extraction, explicit skill gaps, progress, scoring fallback, comparison, privacy, saved runs and access controls. |
| Eight fictional resumes and two JDs | All 16 skill sets matched the references. Hybrid scores and ranks matched Studio's results to the displayed precision. |
| Reflowed resume | Both layouts of Nikhil Sen's resume scored 56.26% on the ML role and neither received Docker credit. |
| Large-pool processing | 1,000 generated, one-page PDF resumes produced 1,000 distinct ranked records in 32 scoring groups. 166 covered all three test requirements. |
| PostgreSQL (earlier HR build) | A local worker processed 65 synthetic records, stopped after the first 32, resumed and restored all 65. Another owner could not list that run. |
| JD formats | The Word example with skill tables, the matching PDF and pasted text returned identical eight-skill selections. The mixed Word/PDF ranking and both viewers passed. |
| GitHub | A live server lookup for the public octocat account returned eight repositories during the test. |
| Ranking benchmark (previous review build) | The updated app produced the same per-job metrics as the prior build. All 660 held-out pairs were scored. |
| Resume viewer (previous checks) | Tested duplicate filenames, a three-page PDF, zoom, text mode, Escape, CSV and reattaching files after reopening a saved run. |
| Chromium | Tested desktop and narrow-screen workflows including the ranking, CSV, skill map, highlighted evidence, comparison, interview questions, GitHub JSON import and saved run recovery. |

The large-pool test exercised the server's upload handler and scoring pipeline. Browser uploads used smaller sets. Real applicant files, simultaneous recruiters, your employer's sign-in service, the Windows launcher and a hosted deployment were outside these checks. The examples verify software behavior and provide no measure of job performance or hiring fairness.
