# AI Resume–Job Matching & Candidate Ranking Platform

LIVE DEMO -> https://ai-resume-job-matcher-by-ayush-sharma-0045.streamlit.app/

An AI-powered resume screening and candidate ranking system that matches resumes against job descriptions using semantic embeddings, NLP-based skill extraction, TF-IDF similarity, and an XGBoost model.

The platform can analyze a single resume against a job description or rank multiple candidates for the same role while providing explainable matching evidence and skill gaps.

---

## 🚀 Features

### Resume Analysis
- Upload a resume in PDF format
- Paste a job description
- Extract resume text automatically
- Calculate semantic similarity between resume and job description
- Detect relevant skills
- Calculate skill coverage
- Identify skill gaps
- Generate explainable matching evidence

### Candidate Ranking
- Upload multiple resumes
- Compare all candidates against the same job description
- Rank candidates by compatibility score
- Display semantic similarity and skill coverage
- Provide candidate-specific explanations

### Hybrid Matching
The final compatibility score combines multiple signals:

```text
Compatibility Score =
    50% Semantic Similarity
  + 20% Skill Coverage
  + 15% TF-IDF Similarity
  + 15% XGBoost Signal
