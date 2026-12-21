"""Re-run the fixed 80/20 preview against the existing labeled test split."""

import argparse
import json
import sys


from . import data, metrics
from .scoring import matcher
import review  # Import after scoring adds the app module directory.


def evaluate(records):
    pools = []
    no_examples = 0
    for split, job, group in records:
        if split != "test":
            continue
        s = matcher.empty_state()
        matcher.set_job(s, job["job_title"] + "\n" + job["text"], "Benchmark", "text")
        inputs = [
            dict(id=str(i), name=str(i), pages=[g[1]], context=s["job"]["context"])
            for i, g in enumerate(group)
        ]
        rows, method, reason = matcher.analyze(inputs, s["job"]["skills"])
        if method != "Hybrid":
            raise RuntimeError(reason)
        original = {r["id"]: r["score"] for r in rows}
        try:
            previews = review.rerank(matcher, s, rows)
            scores = {r["name"]: r["preview"] for r in previews}
        except ValueError as exc:
            if not str(exc).startswith("No applied skill"):
                raise
            no_examples += 1
            scores = original
        pools.append(
            dict(
                labels=[g[2] for g in group],
                features={
                    k: [table[str(i)] for i in range(len(group))]
                    for k, table in (("hybrid", original), ("preview", scores))
                },
            )
        )
        if len(pools) % 10 == 0:
            print(len(pools), "jobs complete", file=sys.stderr, flush=True)
    a, b = [metrics.compute(pools, k) for k in ("hybrid", "preview")]
    return dict(
        commit=data.COMMIT,
        split="existing test",
        jobs=len(pools),
        pairs=sum(len(p["labels"]) for p in pools),
        jobs_without_applied_evidence=no_examples,
        hybrid=metrics.means(a),
        preview=metrics.means(b),
        preview_minus_hybrid=metrics.comparison(b, a),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", default=None)
    print(json.dumps(evaluate(data.read(parser.parse_args().archive)), indent=2))
