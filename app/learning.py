"""Offline, opt-in reviewer experiments. No dependency from the live ranker."""

import hashlib
import json
import math
import os
import secrets
import time

LABELS = ("Relevant", "Not relevant", "Needs further review")
FEATURES = ("Coverage", "Applied fraction", "Evidence strength")
MINIMUM = 20


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def features(row, count):
    return [row["coverage"], row["applied"] / count, row["support"]]


def init(db):
    with db.db(True) as q:
        if db.url:
            q("SELECT pg_advisory_xact_lock(43195418)")
        q("""CREATE TABLE IF NOT EXISTS lens_feedback(
              owner TEXT NOT NULL, k TEXT NOT NULL, payload TEXT NOT NULL, expires BIGINT NOT NULL,
              PRIMARY KEY(owner,k))""")
        q("""CREATE TABLE IF NOT EXISTS lens_versions(
              owner TEXT NOT NULL,k TEXT NOT NULL, payload TEXT NOT NULL, expires BIGINT NOT NULL,
              PRIMARY KEY(owner,k))""")


def expiry():
    return int(time.time()) + 86400 * max(
        1, int(os.getenv("HIRELENS_FEEDBACK_DAYS", "90"))
    )


def purge(db):
    with db.db(True) as q:
        for table in ("lens_feedback", "lens_versions"):
            q("DELETE FROM " + table + " WHERE expires<=?", (int(time.time()),))


def records(db, owner):
    with db.db() as q:
        return [
            db.unpack(r[0])
            for r in q(
                "SELECT payload FROM lens_feedback WHERE owner=? AND expires>? ORDER BY k",
                (owner, int(time.time())),
            )
        ]


def versions(db, owner):
    with db.db() as q:
        rows = q(
            "SELECT payload FROM lens_versions WHERE owner=? AND expires>? ORDER BY k DESC LIMIT 10",
            (owner, int(time.time())),
        )
        return [db.unpack(r[0]) for r in rows]


def save(db, owner, role, person, row, n, label):
    if label not in LABELS:
        raise ValueError("Choose a review label.")
    k = digest(owner, role, person)
    item = dict(
        key=k,
        role=role,
        person=person,
        label=label,
        x=features(row, n),
        baseline=row["score"],
    )
    with db.db(True) as q:
        q(
            "INSERT INTO lens_feedback VALUES (?,?,?,?) ON CONFLICT(owner,k) DO UPDATE SET payload=excluded.payload,expires=excluded.expires",
            (owner, k, db.pack(item), expiry()),
        )


def probability(model, x):
    z = model["intercept"] + sum(a * b for a, b in zip(model["weights"], x))
    return 1 / (1 + math.exp(-max(-50, min(50, z))))


def train(samples):
    """Hold out a complete role and remove repeated documents from its training fold."""
    import numpy as np
    from scipy.optimize import minimize

    samples = [r for r in samples if r["label"] != LABELS[2]]
    if len(samples) < MINIMUM:
        raise ValueError("Collect 20 definite reviews across at least two roles first.")
    for role in sorted({r["role"] for r in samples}):
        test = [r for r in samples if r["role"] == role]
        excluded = {r["person"] for r in test}
        fit = [r for r in samples if r["role"] != role and r["person"] not in excluded]
        if (
            len(test) >= 4
            and len(fit) >= 12
            and all(
                sum(r["label"] == c for r in fit) >= 4
                and any(r["label"] == c for r in test)
                for c in LABELS[:2]
            )
        ):
            break
    else:
        raise ValueError(
            "Choose a separate test role with at least 4 resumes and both decisions. Review at least 12 others across different jobs, including 4 relevant and 4 unrelated resumes."
        )
    x = np.array([[1, *r["x"]] for r in fit])
    y = np.array([r["label"] == LABELS[0] for r in fit], float)

    def loss(w):
        logits = x @ w
        return np.sum(np.logaddexp(0, logits) - y * logits) + 0.25 * (w[1:] @ w[1:])

    opt = minimize(
        loss, np.zeros(4), bounds=[(None, None)] + [(0, None)] * 3, method="L-BFGS-B"
    )
    if not opt.success:
        raise ValueError("Experiment did not converge.")
    model = dict(
        weights=opt.x[1:].tolist(),
        intercept=float(opt.x[0]),
        count=len(fit),
        test=len(test),
        reviewed=len(samples),
    )
    # Compare the ordering of relevant / irrelevant pairs on the same held-out role.
    from sklearn.metrics import roc_auc_score

    truth = [r["label"] == LABELS[0] for r in test]
    model.update(
        auc=float(roc_auc_score(truth, [probability(model, r["x"]) for r in test])),
        baseline=float(roc_auc_score(truth, [r["baseline"] for r in test])),
    )
    return model


def run(db, owner, samples):
    model = train(samples)
    model.update(
        id=str(time.time_ns()) + "-" + secrets.token_hex(3),
        date=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
    )
    with db.db(True) as q:
        q(
            "INSERT INTO lens_versions VALUES(?,?,?,?)",
            (owner, model["id"], db.pack(model), expiry()),
        )
    return model


def handle(db, s, row, cmd):
    owner = s.get("owner")
    if not owner:
        raise ValueError("Connect your browser in Saved runs first.")
    if s.get("demo"):
        raise ValueError("Sample data stays out of feedback. Use your own test files.")
    init(db)
    purge(db)
    job = s["job"]
    role = digest(
        owner,
        sorted(x.casefold() for x in job["skills"]),
        sorted(job.get("context", [])),
        sorted(job.get("priorities", [])),
    )
    person = digest(owner, row["id"])
    k = digest(owner, role, person)
    action = cmd["action"]
    if action == "erase":
        with db.db(True) as q:
            q("DELETE FROM lens_feedback WHERE owner=?", (owner,))
            q("DELETE FROM lens_versions WHERE owner=?", (owner,))
    if action == "label":
        save(db, owner, role, person, row, len(job["skills"]), cmd.get("label"))
    samples = records(db, owner)
    definite = sum(r["label"] != LABELS[2] for r in samples)
    history = versions(db, owner)
    note = ""
    if action == "train":
        run(db, owner, samples)
        history = versions(db, owner)
    elif (
        action == "label"
        and os.getenv("HIRELENS_AUTO_EXPERIMENT") == "1"
        and definite - (history[0]["reviewed"] if history else 0) >= 25
    ):
        try:
            run(db, owner, samples)
            history = versions(db, owner)
            note = "New preview saved."
        except ValueError as exc:
            note = str(exc)
    for v in history:
        v["preview"] = probability(v, features(row, len(job["skills"])))
    return dict(
        label=next((r["label"] for r in samples if r["key"] == k), ""),
        count=definite,
        deferred=len(samples) - definite,
        history=history,
        features=FEATURES,
        note=note,
        days=max(1, int(os.getenv("HIRELENS_FEEDBACK_DAYS", "90"))),
    )
