"""Call the HR app's real extraction and ranking entry points, without file uploads."""

import math
import re
import sys
from pathlib import Path

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import app as matcher

# Keep C++, C#, Node.js and .NET intact. Drop numeric tokens and redaction markers.
TOKEN = re.compile(r"(?<!\w)\.?[a-z][\w]*(?:\.[a-z0-9]+)*(?:\+\+|#)?")
HIDDEN = re.compile(r"\[[A-Z_0-9 ]{2,}\]")


def tokens(text):
    return [
        t
        for t in TOKEN.findall(HIDDEN.sub(" ", text).lower())
        if t not in ENGLISH_STOP_WORDS
    ]


def overlap(terms, cv):
    return len(terms.intersection(cv)) / max(1, len(terms))


def cosine(query, docs):
    matrix = TfidfVectorizer(
        tokenizer=tokens,
        token_pattern=None,
        lowercase=False,
        ngram_range=(1, 2),
        sublinear_tf=True,
    ).fit_transform([query] + docs)
    return (matrix[1:] @ matrix[0].T).toarray().ravel().tolist()


def extract(part, job, pool):
    title = job["job_title"]
    jd = title + "\n" + job["text"]
    skills, _ = matcher.extract_job(jd)
    result = dict(
        split=part,
        job=job["job_id"],
        title=title,
        level=job["role_level"],
        skills=len(skills),
        labels=[t[2] for t in pool],
        n=len(pool),
    )
    if not skills:
        return result
    docs = [
        dict(id=str(i), name=f"Document {i}", pages=[row[1]])
        for i, row in enumerate(pool)
    ]
    ranked, mode, message = matcher.analyze(docs, skills)
    if mode != "Hybrid" or message:
        raise RuntimeError(message or "Hybrid scoring required")
    rows = {v["id"]: v for v in ranked}
    if set(rows) != {d["id"] for d in docs} or len(rows) != len(ranked):
        raise ValueError("Incomplete scores")
    ordered = [rows[d["id"]] for d in docs]
    jd_terms, title_terms = set(tokens(jd)), set(tokens(title))
    cvs = [row[1] for row in pool]
    experience = [row[3] for row in pool]
    result["features"] = {
        "hybrid": [v["score"] for v in ordered],
        "keywords": [overlap(jd_terms, tokens(cv)) for cv in cvs],
        "tfidf": cosine(jd, cvs),
        "coverage": [v["coverage"] for v in ordered],
        "support": [v["support"] for v in ordered],
        "applied": [v["applied"] / len(skills) for v in ordered],
        "work_keywords": [overlap(jd_terms, tokens(w)) for w in experience],
        "work_tfidf": cosine(jd, experience),
        "title_overlap": [overlap(title_terms, tokens(w)) for w in experience],
    }
    for values in result["features"].values():
        if len(values) != len(pool) or not all(map(math.isfinite, values)):
            raise ValueError("Bad scores")
    return result
