"""Independent external labels, separate from the app's development dataset.
Run python -m evaluation.independent [--directory /folder/containing/csvs] [--compare-v3].
All calculations use text inputs and are isolated from the review database.
"""

import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from .metrics import comparison, top_k
from .scoring import matcher as m

SOURCE = "cnamuangtoun/resume-job-description-fit"
VERSION = "08978e21714984bb417547d2c0f9b477f5298163"
DIGESTS = {
    "train": "b86fa488a21258015de1750633a9ac410f701ff96bf533f68978dbe3adec6d40",
    "test": "f3c48f4cc3559bf192ebb9c241a30c601b5b8b3eee6f1656dd4d26dfd4b0887a",
}


def fingerprint(t):
    return hashlib.sha256(t.encode()).hexdigest()


def source(directory):
    grouped = defaultdict(lambda: defaultdict(set))
    for name, digest in DIGESTS.items():
        if directory:
            blob = (directory / (name + ".csv")).read_bytes()
        else:
            url = (
                f"https://huggingface.co/datasets/{SOURCE}/resolve/{VERSION}/{name}.csv"
            )
            with urlopen(url, timeout=160) as response:
                blob = response.read(65000000)
        if hashlib.sha256(blob).hexdigest() != digest:
            raise ValueError("Unexpected source file")
        for r in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
            label = r["label"]
            assert label in ("Good Fit", "Potential Fit", "No Fit")
            grouped[r["job_description_text"]][r["resume_text"]].add(label)
    conflicts = sum(len(v) > 1 for g in grouped.values() for v in g.values())
    groups = {}
    for job, g in grouped.items():
        pairs = [
            (cv, next(iter(labels))) for cv, labels in g.items() if len(labels) == 1
        ]
        if len(pairs) >= 10:
            groups[job] = sorted(
                pairs, key=lambda r: fingerprint("HireLens-v3/" + r[0])
            )
    return groups, conflicts


def score_group(jd, cvs, previous, *, reference=None):
    skills = m.extract_job(jd)[0]
    if not skills:
        # No dropping hard jobs. All candidates tie when the app needs manual skill selection.
        if reference is not None:
            reference.extend([0.0] * len(cvs))
        return np.zeros(len(cvs)), False
    if previous:
        context, must = m.rc.select(m.reading.normalize(jd), skills), None
    else:
        context, must = m.matching.job_options(jd, skills, m.mentioned)
    scores = []
    for i in range(0, len(cvs), m.SCORE_BLOCK):
        docs = [
            {
                "id": str(n),
                "name": "Resume",
                "pages": [t],
                "priorities": must,
                "context": context,
            }
            for n, t in enumerate(cvs[i : i + m.SCORE_BLOCK])
        ]
        rows, label, error = m.analyze(docs, skills)
        if label != "Hybrid":
            raise RuntimeError(error)
        ordered = sorted(rows, key=lambda r: r["position"])
        scores.extend(r["score"] for r in ordered)
        if reference is not None:
            # Same inputs, skills and candidate order. Retain only numeric scores.
            m.matching.rank_v3(ordered, docs, skills, m.load_models()[2], m.mentioned)
            reference.extend(r["score"] for r in ordered)
    return np.array(scores), True


def precision(y, s):
    return top_k(y, s)[0] if sum(y) > 0 else 0.0


def summarize(results):
    a = np.array(results)
    boot = np.random.default_rng(184).choice(a[:, 0], size=(10000, len(a))).mean(axis=1)
    return {
        "jobs": len(a),
        "p5": a[:, 0].mean(),
        "random": a[:, 1].mean(),
        "max_possible": a[:, 2].mean(),
        "interval": np.percentile(boot, [2.5, 97.5]).tolist(),
    }


def evaluate(groups, previous, conflicts, *, compare_v3=False):
    new_outcomes, old_outcomes = [], []
    strict = []
    broad = []
    balanced = []
    resamples = []
    missing = 0
    missed_balanced = 0
    size = 0
    for j, (jd, pairs) in enumerate(
        sorted(groups.items(), key=lambda x: fingerprint(x[0]))
    ):
        cv, labels = zip(*pairs)
        reference = [] if compare_v3 else None
        s, ok = score_group(jd, cv, previous, reference=reference)
        size += len(cv)
        missing += int(not ok)
        good = np.array([label == "Good Fit" for label in labels], int)
        no = np.array([label == "No Fit" for label in labels], int)
        for target, y in ((strict, good), (broad, 1 - no)):
            target.append((precision(y, s), y.mean(), min(1.0, sum(y) / 5)))
        if min(sum(good), sum(no)) >= 5:
            missed_balanced += int(not ok)
            a = s[good == 1]
            b = s[no == 1]
            y = [1] * 5 + [0] * 5
            balanced.append((precision(y, [*a[:5], *b[:5]]), 0.5, 1.0))
            if compare_v3:
                old = np.asarray(reference)
                old_outcomes.append(top_k(y, [*old[good == 1][:5], *old[no == 1][:5]]))
                new_outcomes.append(top_k(y, [*a[:5], *b[:5]]))
            rng = np.random.default_rng(int(fingerprint(jd)[:12], 16))
            scores = [
                precision(
                    y,
                    [
                        *rng.choice(a, 5, replace=False),
                        *rng.choice(b, 5, replace=False),
                    ],
                )
                for i in range(100)
            ]
            resamples.append(np.mean(scores))
        if (j + 1) % 20 == 0:
            print(j + 1, "jobs", flush=True)
    report = {
        "source": SOURCE,
        "version": VERSION,
        "previous": previous,
        "pairs": size,
        "conflicts": conflicts,
        "no_skills": missing,
        "no_skills_balanced": missed_balanced,
        "all_good": summarize(strict),
        "all_good_or_potential": summarize(broad),
        "balanced": summarize(balanced),
        "balanced_100_draw_mean": np.mean(resamples),
    }
    if compare_v3:
        new, old = np.asarray(new_outcomes), np.asarray(old_outcomes)
        report["v3_balanced_p5"] = float(old[:, 0].mean())
        report["paired_vs_v3"] = comparison(new, old)
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--directory", type=Path)
    choices = p.add_mutually_exclusive_group()
    choices.add_argument("--previous", action="store_true")
    choices.add_argument("--evidence-only", action="store_true")
    choices.add_argument(
        "--v3", action="store_true", help="Run the prior evidence and context scorer"
    )
    choices.add_argument(
        "--compare-v3",
        action="store_true",
        help="Pair current and prior scores on the same balanced jobs",
    )
    p.add_argument("--out", type=Path, default=Path("output/independent"))
    args = p.parse_args()
    # Memoize public test features in this process only. No production cache.
    m.matching.terms_for = lru_cache(2000)(m.matching.terms_for)
    cached = m.matching.terms_for
    m.matching.terms_for = lambda pages, mention: cached(tuple(pages), mention)
    m.reading.normalize = lru_cache(75000)(m.reading.normalize)
    m.rc.concepts = lru_cache(2000)(m.rc.concepts)
    m.core.split_evidence = lru_cache(75000)(m.core.split_evidence)
    m.mentioned = lru_cache(75000)(m.mentioned)
    original = m.core.units

    @lru_cache(2000)
    def cached_units(pages):
        return tuple(original(pages))

    m.core.units = lambda pages: iter(cached_units(tuple(pages)))
    # Public benchmark only. Repeated resumes have identical encoder inputs.
    # Never install this cache in the app, which handles private documents.
    encode = m.matching.vectorize
    vectors = {}

    def reuse_vectors(encoder, texts):
        needed = list(dict.fromkeys(t for t in texts if t not in vectors))
        if needed:
            vectors.update(zip(needed, encode(encoder, needed)))
        return np.stack([vectors[t] for t in texts])

    m.matching.vectorize = reuse_vectors
    if args.evidence_only or args.v3:
        m.matching.rank = m.matching.rank_v3
    if args.evidence_only:
        m.matching.role_match = lambda terms, pages: (0.0, 0.0)
    groups, conflicts = source(args.directory)
    report = evaluate(groups, args.previous, conflicts, compare_v3=args.compare_v3)
    args.out.mkdir(parents=True, exist_ok=True)
    report["evidence_only"] = args.evidence_only
    text = json.dumps(report, indent=2)
    (
        args.out
        / (
            "previous.json"
            if args.previous
            else "evidence.json"
            if args.evidence_only
            else "v3.json"
            if args.v3
            else "current.json"
        )
    ).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
