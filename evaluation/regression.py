"""Compare the release on the previously inspected IT split. This is a regression check."""

import argparse
import json
from pathlib import Path
import numpy as np
from . import data, metrics
from .independent import score_group


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archive")
    p.add_argument("--out", type=Path, default=Path("output/regression.json"))
    args = p.parse_args()
    report = {}
    records = data.read(args.archive)
    for subset in ("dev", "test"):
        results = []
        missing = 0
        for part, j, g in records:
            if part != subset:
                continue
            s, ok = score_group(
                j["job_title"] + "\n" + j["text"], [r[1] for r in g], False
            )
            results.append(metrics.top_k([r[2] for r in g], s))
            missing += int(not ok)
        report[subset] = dict(
            jobs=len(results), no_skills=missing, **metrics.means(np.array(results))
        )
        print(subset, report[subset], flush=True)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
