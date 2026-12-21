"""Train research-only models. Never load them into the app or overwrite its weights."""

import numpy as np
from .metrics import compute, means

FEATURES = (
    "hybrid",
    "keywords",
    "tfidf",
    "coverage",
    "support",
    "applied",
    "work_keywords",
    "work_tfidf",
    "title_overlap",
)
BASELINES = ("keywords", "tfidf", "coverage", "hybrid")


def matrix(pool):
    return np.column_stack([pool["features"][name] for name in FEATURES])


def train(pools, monotone=False):
    from xgboost import XGBRanker

    if not pools or any(p["split"] != "train" for p in pools):
        raise ValueError("Only training jobs are allowed in fit")
    # One group per opening. Fitting never receives IDs or candidate order as features.
    model = XGBRanker(
        objective="rank:pairwise",
        n_estimators=60,
        learning_rate=0.06,
        max_depth=3,
        min_child_weight=8,
        reg_lambda=4.0,
        random_state=904,
        tree_method="hist",
        device="cpu",
        n_jobs=1,
        monotone_constraints=(1,) * len(FEATURES) if monotone else None,
    )
    model.fit(
        np.vstack([matrix(p) for p in pools]),
        np.concatenate([p["labels"] for p in pools]),
        group=[p["n"] for p in pools],
    )
    return model


def predict(model, pools, name="experiment"):
    for p in pools:
        if p["split"] == "train":
            raise ValueError("Use unseen jobs for evaluation")
        p["features"][name] = model.predict(matrix(p)).tolist()


def should_train(dev):
    if not dev or any(p["split"] != "dev" for p in dev):
        raise ValueError("Only development jobs can trigger training")
    current = means(compute(dev, "hybrid"))["ndcg_at_5"]
    return current < max(
        means(compute(dev, b))["ndcg_at_5"] for b in ("keywords", "tfidf")
    )


def diagnostic(model, pools):
    # These are paired feature probes, not input edits to a real resume.
    # A decline as TF-IDF rises can reflect properties of how negatives were selected.
    x = np.vstack([matrix(p) for p in pools])
    return {name: probe(model, x, i) for i, name in enumerate(FEATURES)}


def probe(model, x, i):
    lo, hi = np.percentile(x[:, i], [25, 75])
    lower, upper = x.copy(), x.copy()
    lower[:, i], upper[:, i] = lo, hi
    delta = model.predict(upper) - model.predict(lower)
    return dict(
        q25=float(lo),
        q75=float(hi),
        mean_change=float(delta.mean()),
        falls=float(np.mean(delta < -1e-6)),
        rises=float(np.mean(delta > 1e-6)),
    )
