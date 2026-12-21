"""Fit a constrained pairwise ranking head. Uses the project's older training split only."""

import json
import argparse
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from . import data
from .scoring import matcher as m
import matching

PRIOR = np.array([0.43, 0.28, 0.09, 0.10, 0.10])
FIELDS = [
    "role_similarity",
    "skill_examples",
    "skills_found",
    "role_terms",
    "work_examples",
]


def pool(jd, cvs):
    state = m.empty_state()
    m.set_job(state, jd, "Benchmark", "text")
    job = state["job"]
    sk = job["skills"]
    if not sk:
        return None
    docs = [
        dict(
            id=str(i),
            name="Example",
            pages=[cv],
            context=job["context"],
            priorities=job["priorities"],
        )
        for i, cv in enumerate(cvs)
    ]
    rows, _, _ = m.analyze(docs, sk, coverage_reason="feature pass")
    rows = sorted(rows, key=lambda r: r["position"])
    x = matching.features(rows, docs, sk, m.load_models()[2], m.mentioned)
    return rows, x


def fit(pools):
    def loss(w):
        total = []
        for rows, x, y in pools:
            s = np.asarray([matching.score(row, v, w) for row, v in zip(rows, x)])
            margin = s[y == 1, None] - s[y == 0]
            total.append(np.logaddexp(0, -5 * margin).mean())
        return np.mean(total) + 0.23 * np.square(w - PRIOR).sum()

    result = minimize(
        loss,
        PRIOR,
        method="SLSQP",
        bounds=[(0.35, 0.55), (0.22, 0.36), (0.05, 0.15), (0.03, 0.17), (0.03, 0.18)],
        constraints=[dict(type="eq", fun=lambda w: w.sum() - 1)],
        options={"ftol": 1e-10},
    )
    if not result.success or not np.isclose(result.x.sum(), 1):
        raise ValueError("Optimization failed")
    return result.x


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive")
    parser.add_argument("--out", type=Path, default=Path("output/ranking_weights.json"))
    args = parser.parse_args()
    records = data.read(args.archive)
    training = []
    for part, j, g in records:
        if part != "train":
            continue
        block = pool(j["job_title"] + "\n" + j["text"], [r[1] for r in g])
        if block is not None:
            training.append((*block, np.asarray([r[2] for r in g])))
        if len(training) % 25 == 0:
            print("Jobs processed", len(training), flush=True)
    weights = fit(training)
    result = dict(
        names=FIELDS,
        weights=weights.tolist(),
        jobs=len(training),
        pairs=sum(len(g[-1]) for g in training),
        source=data.COMMIT,
    )
    print(result, flush=True)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
