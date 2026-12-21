# HireLens

Screen resumes against a job description, compare candidates and check the examples behind each match. All six review tools are available in Streamlit and in the local web app.

**New in this version**  
Star important skills, filter the list by work experience and see what to ask each candidate. Your priorities change the order without removing candidates. Check the suggested stars before you start. A resume can leave out skills a person actually has.

![Ranking screen with fictional resumes](docs/rankings.png)

## Deploy to Streamlit

1. Open [Streamlit Community Cloud](https://share.streamlit.io/) and choose **Create app**.
2. Select the HireLens repository and the branch containing this update. Set **Main file path** to `streamlit_app.py`.
3. Choose Python **3.12** under **Advanced settings**, then click **Deploy**.
4. Open **Try sample** and select **Rank candidates**. Test **Second look** to load the second model.

The app includes the compiled interface. No separate API or Node server is needed for screening. The first run downloads the language models. If the app shows a skills-only warning, full matching is unavailable until the models load.

Use fictional resumes for a public demo. Free hosting has resource limits. Treat local saved runs and feedback as temporary. For private team use, see the [sign-in and storage guide](OPERATIONS.md). The separate ATS integration and Docker setup are described in [deployment](DEPLOYMENT.md).

To use Streamlit on your computer, run these commands in a Python 3.12 virtual environment from the project folder.

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

## Start the FastAPI version on Windows

1. Extract the full ZIP to a new folder. Open the folder containing `start.py`. Keep your previous project as a backup.
2. Double-click **Start-Windows.cmd** or run `.\Start-Windows.cmd` in PowerShell from that folder. It looks for a 64-bit Python 3.12, 3.13 or 3.11 installation and installs dependencies in `.venv` on the first run.
3. Leave the terminal open. Visit [the local workspace](http://127.0.0.1:8000) if the browser does not open. Stop it with Ctrl+C.

Run `py -0p` to list installed Python versions. If no compatible runtime is listed, install 64-bit Python 3.12 with the Python launcher, reopen the terminal and retry. You can also use this manual setup. Replace `-3.12` with your installed version if needed.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

On Linux or macOS, run the commands below in the project folder.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python start.py
```

The installer needs internet and space for the ML libraries. React is already built. MiniLM downloads on first use. If the model cannot load, all applicants in that run receive a clearly labeled skill coverage score. The optional reranker downloads its own model on first use. The two transformer downloads total about 180 MB. See [Deployment](DEPLOYMENT.md) for offline model paths and team infrastructure.

## Two-minute demo

1. Choose **Try sample → Rank candidates**. Select a skill under **Work examples** to see who has used it. Select it again to clear the filter. Open a candidate to read the examples.
2. Open Asha Mehta and choose **What if?**. Enter “I managed Git repositories for five developers using Git for version control.” Run **Recalculate match**. Git moves from listed to detailed evidence in this scenario. Close it to see the unchanged result.
3. Return to rankings. Try **Compare candidates → Explain differences**. Then inspect **Second look**. The preview cannot change the main order.
4. To test an actual upload, start over, select Candidate ranking and use the fictional files below.

## Review test kit

The `examples/05_Review` folder contains three resumes and one image-only job description. Install Tesseract for the scanned JD, or paste `Required skills: Python, SQL, Docker, Git and Pandas.`

| File | What to check |
| --- | --- |
| Scanned_JD.pdf | OCR should recover the five requirements. Check the skills. |
| Dev_Rao.pdf and Dev_R_edit.docx | Select both in the same batch. Similar resumes should show roughly 88% overlap. The two work entries span 48 unique months with 12 concurrent months. The eight-year claim needs clarification. |
| Lina_Kumar.pdf | Experience & checks points out a conflicting Docker claim and repeated SQL. |

You can queue this batch under **Run in background**, reopen the finished ranking and view the Word resume. Try **Reviewer feedback** on an uploaded document. The built-in Try sample button deliberately disables learning. Use a separate test browser profile and erase any test labels before real use.

## What the controls do

| Where | Use |
| --- | --- |
| Screening | Paste a job description or upload PDF or DOCX. Star must-haves. Remove unrelated skills or extra job words. Select one or many PDF or DOCX resumes. Files are limited to 8 MB each. Larger selections are transferred in groups. |
| Ranking | Inspect gaps, sort through the skill map, export a filtered CSV or open any candidate's original PDF or extracted Word text. Exact duplicate text is skipped at upload. The separate similar-resumes check only suggests pairs to inspect. |
| Experience & checks | Read the timeline, responsibility examples, unusual PDF text, contradictory claims and repeated terms. Verify these observations with the person. The flags do not change the score. |
| What if? | Temporarily append a hypothetical example and rescore both copies using the original settings. A lower score or no change is possible. |
| Reviewer feedback | Choose Relevant, Not relevant or Needs further review. Once you have enough reviews, preview how past choices could change the match. The preview leaves the current rankings intact. |
| Second look | View an alternate order for the first 20 candidates. This gives extra weight to work examples that fit the role. |
| Compare | See which requirements have different levels of evidence and read the supporting passages side by side. |
| Saved screenings | Connect only a private browser. Saved screenings include encrypted extracted text and expire after 24 hours by default. Reattach the original PDF to recover its layout. Original files stay out of the database. |

Job and resume processing uses English by default. A limited local dictionary also recognizes selected Hindi, Spanish and French headings, skills, exclusions and action phrases. Try `आवश्यक कौशल: पायथन, मशीन लर्निंग, एसक्यूएल`. Inspect ambiguous wording, dates and OCR manually. The semantic models and benchmark are English-focused.

Scans require the separate **Tesseract OCR** program. Make `tesseract --version` work in the terminal, install it in its usual Windows Program Files location, or set `HIRELENS_TESSERACT` to the executable. For multiple OCR languages, install the corresponding language files, set `$env:HIRELENS_OCR_LANG="eng+hin+spa+fra"` in PowerShell and run the launcher from that shell. OCR is attempted on image pages with very little selectable text. Complicated mixed pages can still be missed. The Docker image includes these language packs.

## Check your installation

Run the following commands with the virtual environment active.

```bash
python -m unittest discover -s tests -q
python verify.py
```

The examples check that the app reads skills correctly. For the separate ranking study, see [validation and test instructions](evaluation/VALIDATION.md). For server settings and team use, see [deployment](DEPLOYMENT.md).

## Try eight fictional resumes

1. Select **Start over** if a job is active. Choose **Candidate ranking**.
2. Upload `examples/01_JDs/ML_Job_Description.docx` or the corresponding PDF. Keep the eight selected skills and leave Demand forecasting under suggestions.
3. Select all eight PDFs from `examples/02_Resumes` and click **Rank candidates**.
4. Check Isha Nair's applied examples and compare them with Kabir Jain's list. In **Skill map**, select Docker for Nikhil Sen. The source says he has no prior experience with it.
5. Try the alternate Nikhil PDF in `examples/04_Optional_Check` or repeat the exercise with `DA_Job_Description.pdf`. The reference outputs are in `examples/03_Results/hybrid.csv`.

A match score is a guide for human review. A skill missing from a written resume can still be worth asking about. No one is automatically accepted or rejected.

## Snowfall

Use the snowflake in the top bar to turn snowfall on or off. The browser remembers your choice. Snow stays out of the resume viewer and is disabled when reduced motion is enabled.
