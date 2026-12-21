"""Re-run the fictional PDF kit on this installation. Never reads user resumes."""

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "app"))
import app as matcher

KIT = ROOT / "examples"


def benchmark():
    with (KIT / "Expected_skills.csv").open(encoding="utf-8-sig") as f:
        expected = {(r["Role"], r["Candidate"]): r for r in csv.DictReader(f)}

    def read_pdf(path):
        return matcher.pdf_pages(path.read_bytes(), "fixture")[0]

    docs = [
        dict(name=p.name, id=p.stem, pages=read_pdf(p))
        for p in sorted((KIT / "02_Resumes").glob("*.pdf"))
    ]
    output = []
    for code, name in [("ML", "Machine Learning Engineer"), ("DA", "Data Analyst")]:
        jd = "\n".join(read_pdf(KIT / "01_JDs" / f"{code}_Job_Description.pdf"))
        skills, pending = matcher.extract_job(jd)
        terms, required = matcher.matching.job_options(jd, skills, matcher.mentioned)
        for doc in docs:
            doc["context"] = terms
            doc["priorities"] = required
        rows, label, message = matcher.analyze(docs, skills)
        if label != "Hybrid":
            raise RuntimeError(message)
        if len(skills) != 8 or len(rows) != 8:
            raise ValueError(f"{code}: unexpected number of selected skills or resumes")
        print(name, "|", ", ".join(skills), "| Pending", pending)
        for i, row in enumerate(rows, 1):
            person = row["id"].replace("_", " ")
            reference = expected[name, person]
            match = {s for s, ev in zip(skills, row["evidence"]) if ev["level"]}
            target = set(reference["Expected skills"].split(", ")) - {"None"}
            gaps = set(reference["Expected gaps"].split(", ")) - {"None"}
            if target != match or set(skills) - match != gaps:
                raise ValueError(f"{person}: skill discrepancy {match ^ target}")
            output.append(
                dict(
                    role=name,
                    rank=i,
                    person=person,
                    match_percent=round(100 * row["score"], 2),
                    credited=row["covered"],
                    applied=row["applied"],
                    selected=len(skills),
                    flags=", ".join(row["flags"]),
                    skills=", ".join(s for s in skills if s in match),
                )
            )
            print(i, person, output[-1]["match_percent"], len(match), "skills")
        if code == "ML":
            original = next(r for r in rows if r["id"] == "Nikhil_Sen")
            second = dict(
                id="variant",
                context=terms,
                priorities=required,
                name="alternate.pdf",
                pages=read_pdf(KIT / "04_Optional_Check" / "Nikhil_Sen_reflow.pdf"),
            )
            rerun, mode, _ = matcher.analyze([second], skills)
            drift = 100 * abs(original["score"] - rerun[0]["score"])
            if (
                mode != "Hybrid"
                or drift > 0.01
                or any(
                    r["evidence"][skills.index("Docker")]["level"]
                    for r in [original, rerun[0]]
                )
            ):
                raise ValueError("Wrapped negative statement changed credit or score")
            print("Reflow test score drift in points", round(drift, 4))
    print(
        "16 fictional resume/JD comparisons passed. This checks extracted skills, not hiring quality."
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    records = benchmark()
    if args.csv:
        with args.csv.open("x", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
