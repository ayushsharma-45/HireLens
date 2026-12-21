"""Run with python -m evaluation.run from the project root."""

import argparse
import csv
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import platform

from . import data, experiment as exp
from .metrics import METRICS, DRAWS, SEED, compute, means, comparison
from .scoring import ROOT, extract, matcher


def describe(rows):
    active = [p for p in rows if p["skills"]]
    return dict(
        jobs=len(rows),
        pairs=sum(p["n"] for p in rows),
        jobs_scored=len(active),
        pairs_scored=sum(p["n"] for p in active),
        positives=sum(sum(p["labels"]) for p in active),
        manual_job_ids=[p["job"] for p in rows if not p["skills"]],
    )


def metadata():
    packages = (
        "numpy",
        "scikit-learn",
        "xgboost",
        "sentence-transformers",
        "transformers",
        "torch",
        "pandas",
        "streamlit",
    )
    files = [ROOT / "app" / f for f in ("app.py", "analytics_core.py")] + [
        matcher.MODEL_PATH,
        matcher.VECTORIZER_PATH,
    ]
    encoder = matcher.load_models()[2]
    return dict(
        dataset=data.COMMIT,
        python=platform.python_version(),
        packages={
            pkg: import_module(
                {
                    "scikit-learn": "sklearn",
                    "sentence-transformers": "sentence_transformers",
                }.get(pkg, pkg)
            ).__version__
            for pkg in packages
        },
        bootstrap={"draws": DRAWS, "seed": SEED},
        encoder_class=type(encoder).__name__,
        encoder_device=str(encoder.device),
        sha256={
            str(f.relative_to(ROOT)).replace("\\", "/"): sha256(
                f.read_bytes()
            ).hexdigest()
            for f in files
        },
    )


def results(groups, trained):
    names = list(exp.BASELINES) + list(trained)
    summary = {
        "metadata": metadata(),
        "data": {s: describe(p) for s, p in groups.items()},
    }
    dev, test = ([p for p in groups[s] if p["skills"]] for s in ("dev", "test"))
    a = {name: compute(test, name) for name in names}
    summary["dev"] = {name: means(compute(dev, name)) for name in names}
    summary["test"] = {name: means(scores) for name, scores in a.items()}
    summary["test"]["random_expectation"] = dict.fromkeys(
        METRICS, sum(sum(p["labels"]) / p["n"] for p in test) / len(test)
    )
    summary["paired_test"] = {
        f"{model}_minus_{base}": comparison(a[model], a[base])
        for base in ("keywords", "hybrid")
        for model in names
        if model != base
    }
    summary["test_probes"] = {
        name: exp.diagnostic(model, test) for name, model in trained.items()
    }
    summary["test_by_level"] = {}
    for level in sorted(set(j["level"] for j in test)):
        ix = [i for i, p in enumerate(test) if p["level"] == level]
        summary["test_by_level"][level] = {
            "jobs": len(ix),
            "metrics": {name: means(sc[ix]) for name, sc in a.items()},
        }
    per_job = []
    for part in ("train", "dev", "test"):
        for p in groups[part]:
            r = {k: p[k] for k in ("split", "job", "title", "level", "n", "skills")}
            r["status"] = (
                "manual"
                if not p["skills"]
                else "fit_pool"
                if part == "train"
                else "evaluated"
            )
            if r["status"] == "evaluated":
                for name in names:
                    for metric, v in zip(METRICS, compute([p], name)[0]):
                        r[name + "_" + metric] = round(float(v), 8)
            per_job.append(r)
    return summary, per_job


def run(records):
    def measure(split):
        split_rows = [v for v in records if v[0] == split]
        pools = []
        for i, v in enumerate(split_rows, 1):
            pools.append(extract(*v))
            if i % 25 == 0 or i == len(split_rows):
                print(f"{split:>5}   {i}/{len(split_rows)} jobs", flush=True)
        groups[split] = pools
        return [p for p in pools if p["skills"]]

    groups, trained = {}, {}
    matcher.load_models()  # Refuse coverage-only fallback.
    dev = measure("dev")
    train = measure("train")
    if exp.should_train(dev):
        for name, mono in [("experiment", False), ("constrained", True)]:
            trained[name] = exp.train(train, monotone=mono)
            exp.predict(trained[name], dev, name)
    test = measure("test")
    for name, model in trained.items():
        exp.predict(model, test, name)
    return results(groups, trained)


def write(folder, summary, per_job):
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
    )
    with (folder / "by_job.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(dict.fromkeys(k for row in per_job for k in row)),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(per_job)
    print("Held-out metrics")
    print("Method                    P@5    R@5   NDCG@5")
    for name, values in summary["test"].items():
        print(f"{name:22s}  " + "  ".join(f"{values[m]:.4f}" for m in METRICS))
    print("Per-job results and summary saved in", folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive", type=Path, help="Local copy of the authors' source ZIP (optional)."
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "output" / "benchmark",
        help="Folder for summary.json and by_job.csv",
    )
    args = parser.parse_args()
    write(args.out, *run(data.read(args.archive)))
