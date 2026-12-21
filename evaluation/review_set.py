"""Make an unrated worksheet, then evaluate an independent review without saving resume text."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
import numpy as np
from .scoring import matcher as m
from .independent import precision, summarize

FORM = ["Job", "File", "Job fingerprint", "Resume fingerprint", "Relevant"]
TYPES = (".pdf", ".docx", ".txt")


def digest(text):
    # Catch exact copies and common whitespace-only reflows.
    key = re.sub(r"\s+", "", text.casefold())
    if not key:
        raise ValueError("Blank input")
    return hashlib.sha256(key.encode()).hexdigest()


def pages(path):
    if path.stat().st_size > m.FILE_MB * 1024**2:
        raise ValueError(f"File too large: {path.name}")
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return m.read_word(path.read_bytes())[0]
    if suffix == ".pdf":
        lines, warning = m.pdf_pages(path.read_bytes(), "review document")
        if warning:
            print(f"Check {path.name} before using the results. {warning}")
        return lines
    if suffix == ".txt":
        return [path.read_text(encoding="utf-8-sig")]
    raise ValueError(f"Expected a PDF, DOCX or TXT file: {path.name}")


def collect(root):
    jobs = {}
    manifest = {}
    job_ids = set()
    for role in sorted(
        p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")
    ):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", role.name):
            raise ValueError("Use a job ID like J001.")
        files = sorted(p for p in role.iterdir() if not p.name.startswith("."))
        jd = [p for p in files if p.stem.lower() == "job" and p.suffix.lower() in TYPES]
        if len(jd) != 1:
            raise ValueError(f"Expected one job description in {role.name}.")
        text = "\n".join(pages(jd[0]))
        fingerprint = digest(text)
        if fingerprint in job_ids:
            raise ValueError("Repeated job description")
        job_ids.add(fingerprint)
        seen = set()
        docs = []
        for path in files:
            if path == jd[0]:
                continue
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", path.stem):
                raise ValueError("Use coded resume filenames like C001.pdf.")
            cv = pages(path)
            code = digest("\n".join(cv))
            if code in seen:
                raise ValueError(f"Repeated resume for {role.name}.")
            seen.add(code)
            docs.append(dict(id=path.name, name=path.name, pages=cv))
            manifest[(role.name, path.name)] = (fingerprint, code)
        if len(docs) < 5:
            raise ValueError("Each job needs at least five resumes.")
        jobs[role.name] = (text, docs)
    if not jobs:
        raise ValueError("Add one directory per job.")
    return jobs, manifest


def prepare(sheet, manifest):
    with sheet.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FORM)
        for key, value in manifest.items():
            writer.writerow([*key, *value, ""])


def ratings(sheet, manifest):
    out = {}
    with sheet.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        if next(reader, None) != FORM:
            raise ValueError("Keep the original worksheet headers.")
        for role, name, jd, cv, label in reader:
            key = (role, name)
            if key in out or manifest.get(key) != (jd, cv):
                raise ValueError(
                    "Repeated row or changed documents. Check your review files."
                )
            if label.strip() not in {"0", "1"}:
                raise ValueError("Every resume needs a 1 or 0.")
            out[key] = int(label)
    if set(out) != set(manifest):
        raise ValueError("Missing reviews. Rate all resumes.")
    return out


def evaluate(jobs, labels):
    outcomes = []
    no_skills = 0
    for role, (text, docs) in jobs.items():
        state = m.empty_state()
        m.set_job(state, text, "Evaluation", "text")
        job = state["job"]
        scores = []
        if not job["skills"]:
            scores = [0.0] * len(docs)
            no_skills += 1
        else:
            for i in range(0, len(docs), m.SCORE_BLOCK):
                part = [
                    dict(d, context=job["context"], priorities=job["priorities"])
                    for d in docs[i : i + m.SCORE_BLOCK]
                ]
                rows, mode, reason = m.analyze(part, job["skills"])
                if mode != "Hybrid":
                    raise RuntimeError(reason)
                scores.extend(
                    r["score"] for r in sorted(rows, key=lambda r: r["position"])
                )
        y = [labels[role, d["id"]] for d in docs]
        outcomes.append((precision(y, scores), float(np.mean(y)), min(1.0, sum(y) / 5)))
    return dict(pairs=len(labels), manual_skill_review=no_skills, **summarize(outcomes))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["prepare", "evaluate"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    jobs, manifest = collect(args.directory)
    path = args.directory / "ratings.csv"
    if args.step == "prepare":
        prepare(path, manifest)
        print(
            f"Created {path}. Have an independent reviewer fill in Relevant with 1 or 0 for every resume before viewing results."
        )
    else:
        print(json.dumps(evaluate(jobs, ratings(path, manifest)), indent=2))


if __name__ == "__main__":
    main()
