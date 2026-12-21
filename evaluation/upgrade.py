"""Run from the project folder with python -m evaluation.upgrade [--archive file.zip]."""

import argparse, json
from collections import Counter
from . import data, metrics
from .scoring import matcher
import role_context as rc


def train(records):
    delta = Counter()
    for part, j, g in records:
        if part != "train":
            continue
        t = rc.concepts(j["job_title"] + "\n" + j["text"], True)
        for _, cv, y, _ in g:
            for term in t & rc.concepts(cv):
                delta[term] += 2 * y - 1
    return {k: min(30, v) for k, v in sorted(delta.items()) if v >= 6}


def compare(records, cache=None):
    results = {}
    for split in ("dev", "test"):
        pools = []
        for part, j, g in records:
            if part != split:
                continue
            jd = j["job_title"] + "\n" + j["text"]
            sk = matcher.extract_job(jd)[0]
            if not sk:
                raise ValueError("Missing skills")
            terms = rc.select(jd, sk)
            if cache:
                old = cache[j["job_id"]]["features"]
                new = [rc.adjust(h, terms, r[1])[0] for h, r in zip(old["hybrid"], g)]
            else:
                from .scoring import extract

                old = extract(part, j, g)["features"]
                docs = [
                    dict(id=str(i), name="CV", pages=[r[1]], context=terms)
                    for i, r in enumerate(g)
                ]
                rows, label, _ = matcher.analyze(docs, sk)
                if label != "Hybrid":
                    raise RuntimeError("Model unavailable")
                new = [r["score"] for r in sorted(rows, key=lambda x: int(x["id"]))]
                for score, h, r in zip(new, old["hybrid"], g):
                    if abs(score - rc.adjust(h, terms, r[1])[0]) > 1e-5:
                        raise ValueError("Score mismatch")
            pools.append(
                dict(labels=[r[2] for r in g], features=dict(**old, updated=new))
            )
        scores = {
            n: metrics.compute(pools, n) for n in ("updated", "hybrid", "keywords")
        }
        results[split] = {n: metrics.means(v) for n, v in scores.items()}
        for n in ["hybrid", "keywords"]:
            results[split]["vs_" + n] = metrics.comparison(scores["updated"], scores[n])
        results[split]["jobs"] = len(pools)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive")
    records = data.read(parser.parse_args().archive)
    if train(records) != rc.WEIGHTS:
        raise ValueError("Training result differs")
    print(json.dumps(compare(records), indent=2))
