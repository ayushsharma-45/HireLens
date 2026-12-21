"""Binary ranking metrics with fractional credit for ties and equal weight per job."""

import math
from itertools import groupby

import numpy as np

METRICS = ("precision_at_5", "recall_at_5", "ndcg_at_5")
SEED = 904
DRAWS = 10000


def top_k(labels, scores, k=5):
    if not 1 <= k <= len(labels) or len(labels) != len(scores):
        raise ValueError("Insufficient pool or scores")
    if (
        any(v not in (0, 1) for v in labels)
        or not sum(labels)
        or not all(map(math.isfinite, scores))
    ):
        raise ValueError("Expected binary labels, positive support and finite scores")
    # Within a tie, each rank has the same marginal probability of relevance.
    ordered = sorted(
        zip((round(float(s), 6) for s in scores), labels), key=lambda t: -t[0]
    )
    expected = []
    for _, block in groupby(ordered, key=lambda t: t[0]):
        values = [v for _, v in block]
        expected.extend(
            [sum(values) / len(values)] * min(k - len(expected), len(values))
        )
        if len(expected) == k:
            break
    discounts = [1 / math.log2(i + 2) for i in range(k)]
    dcg = sum(p * w for p, w in zip(expected, discounts))
    ideal = sum(discounts[: min(k, sum(labels))])
    return (sum(expected) / k, sum(expected) / sum(labels), dcg / ideal)


def compute(pools, name):
    return np.asarray([top_k(p["labels"], p["features"][name]) for p in pools])


def means(values):
    return dict(zip(METRICS, values.mean(axis=0).tolist()))


def comparison(a, b):
    """Paired percentile intervals. Only whole openings are resampled."""
    if len(a) != len(b) or not len(a):
        raise ValueError("Need equally sized, paired outcomes")
    delta = a - b
    idx = np.random.default_rng(SEED).integers(0, len(delta), size=(DRAWS, len(delta)))
    low, high = np.percentile(delta[idx].mean(axis=1), [2.5, 97.5], axis=0)
    return {
        metric: {
            "difference": float(col.mean()),
            "ci95": [float(lo), float(hi)],
            "wins": int((col > 1e-10).sum()),
            "ties": int((abs(col) <= 1e-10).sum()),
            "losses": int((col < -1e-10).sum()),
        }
        for metric, col, lo, hi in zip(METRICS, delta.T, low, high)
    }
