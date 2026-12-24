"""Fit nonnegative role and task weights from the pinned IT archive only."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from . import data
from .scoring import matcher as m


def features(job, rows, terms):
    jd = job["job_title"] + "\n" + job["text"]
    skills = m.extract_job(jd)[0]
    context = set(m.matching.job_options(jd, skills, m.mentioned)[0])
    block = []
    labels = []
    for _, cv, y, _ in rows:
        _, used, _ = m.matching.terms_for([cv], m.mentioned)
        hits = (m.rc.concepts(cv) & context, used & context)
        block.append([float(term in hit) for hit in hits for term in terms])
        labels.append(y)
    return np.array(block), np.array(labels), context.union(skills)


def fit(blocks):
    # Compare candidates for the same job. Give each job a total weight of one,
    # even if it has more negative examples. Zero is the prior for every term.
    differences, mass = [], []
    for x, labels in blocks:
        pos, neg = x[labels == 1], x[labels == 0]
        if not len(pos) or not len(neg):
            raise ValueError("Need both classes within every job")
        pairs = (pos[:, None] - neg).reshape(-1, x.shape[1])
        differences.append(pairs)
        mass.extend([1 / len(pairs)] * len(pairs))
    matrix, weights = np.vstack(differences), np.asarray(mass)

    def loss(coef):
        margin = matrix @ coef
        cost = weights @ np.logaddexp(0, -margin) + 2 * (coef @ coef)
        gradient = -matrix.T @ (weights * expit(-margin)) + 4 * coef
        return cost, gradient

    initial = np.zeros(matrix.shape[1])
    result = minimize(
        loss, initial, jac=True, method="L-BFGS-B", bounds=[(0, None)] * len(initial)
    )
    if not result.success or not np.isfinite(result.x).all():
        raise ValueError("Role fit did not converge")
    return result.x.reshape(2, -1).T


def train(records, refit=False):
    splits = ["train", "dev"] if refit else ["train"]
    terms = sorted(m.matching.WORK)
    blocks = []
    profiles = defaultdict(Counter)
    for part, job, rows in records:
        if part in splits:
            x, y, topics = features(job, rows, terms)
            blocks.append((x, y))
            profiles[job["job_title"]].update(topics)
            if len(blocks) % 50 == 0:
                print("Jobs processed", len(blocks), flush=True)
    weights = fit(blocks)
    return {
        "source": data.COMMIT,
        "splits": splits,
        "jobs": len(blocks),
        "pairs": sum(len(y) for _, y in blocks),
        # Keep only recurring topics in the public IT role profiles.
        "profiles": {
            title: {k: n for k, n in sorted(counts.items()) if n >= 3}
            for title, counts in sorted(profiles.items())
        },
        "columns": ["in_context", "used_in_action"],
        "weights": {
            term: np.round(v, 5).tolist()
            for term, v in zip(terms, weights)
            if max(v) > 0.05
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive")
    parser.add_argument("--refit", action="store_true", help="Include development jobs")
    parser.add_argument("--out", type=Path, default=Path("output/work_weights.json"))
    args = parser.parse_args()
    result = train(data.read(args.archive), args.refit)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print("Jobs", result["jobs"], "pairs", result["pairs"])


if __name__ == "__main__":
    main()
