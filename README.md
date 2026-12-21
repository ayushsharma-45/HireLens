# HireLens

HireLens ranks resumes against a job description and shows recruiters the passages behind each match.

[Open HireLens](https://hirelenssmart.streamlit.app/) · Choose **Try sample** → **Rank candidates** to explore four fictional resumes.

## The problem

Two applicants list SQL. One also explains how they used it to find duplicate payments. A keyword search finds both, so a recruiter still has to read each resume to spot the difference.

## How it works

1. Paste a job description or upload a PDF or DOCX. Review the skills HireLens finds and mark the ones that matter most.
2. Upload one resume or a batch. HireLens gives more weight to skills used in projects and jobs than to skills listed on their own.
3. Compare candidates side by side. Open their resumes and use the suggested interview questions to follow up on gaps.

## Technology

- **Python and Streamlit** run the app. **React** powers the review screens.
- **MiniLM**, a Sentence Transformers model, compares the meaning of job requirements and resume text.
- **PyMuPDF** reads PDFs, **Tesseract OCR** reads scanned pages, and a **DOCX parser** extracts text from Word files.

[Ranking evaluation](evaluation/VALIDATION.md) · [Deployment guide](DEPLOYMENT.md)
