"""Role evidence for the ranker. No raw resume fields enter the area profiles."""

import json
from functools import lru_cache
from math import sqrt
from pathlib import Path


@lru_cache(maxsize=1)
def areas():
    path = Path(__file__).with_name("work_areas.json")
    return {
        name: frozenset(words)
        for name, words in json.loads(path.read_text(encoding="utf8")).items()
    }


@lru_cache(maxsize=1)
def model():
    path = Path(__file__).with_name("work_weights.json")
    return json.loads(path.read_text(encoding="utf8"))


def profile(topics):
    # A lone term is weak evidence. Count each distinct topic once per area.
    terms = {w.casefold() for w in topics}
    return {
        label: max(0.0, len(terms & vocabulary) - 0.6)
        for label, vocabulary in areas().items()
    }


def related(job, resume):
    shared = [k for k in job if job[k] > 1 and resume[k] > 1]
    shared.sort(key=lambda k: -job[k] * resume[k])
    product = sum(job[k] * resume[k] for k in job)
    norm = sqrt(sum(v * v for v in job.values()) * sum(v * v for v in resume.values()))
    similarity = min(1.0, product / norm) if norm else 0.0
    confidence = min(1.0, max(job.values()) / 3)
    return similarity, confidence, shared[:3]


def training_support(skills, context):
    # Cosine to the nearest training title profile. Only the job determines
    # the mix. Adding or removing another candidate never changes it.
    topics = set(skills).union(context)
    if not topics:
        return 0.0
    best = 0.0
    for center in model()["profiles"].values():
        norm = sqrt(len(topics) * sum(n * n for n in center.values()))
        if norm:
            best = max(best, sum(center.get(k, 0) for k in topics) / norm)
    # Fade out on unfamiliar work, with a ceiling even for close matches.
    return 0.70 * min(1.0, max(0.0, (best - 0.40) / 0.20))


def work_score(context, in_sentence, in_action, training_share):
    # Less influence when few of the selected terms have training support.
    terms = set(context)
    table = model()["weights"]
    supported = sorted(terms & table.keys())
    if not supported:
        return 0.0, 0.0
    total = sum(sum(table[t]) for t in supported)
    value = sum(
        table[t][0] * (t in in_sentence) + table[t][1] * (t in in_action)
        for t in supported
    )
    support = min(1.0, len(supported) / 8)
    return training_share * support, value / total


def combine(row, base, work, alignment):
    similarity, confidence, shared = alignment
    if not row["covered"]:
        # Weak, indirect evidence is kept below every direct match. Never
        # manufacture a skill hit, or override an explicit denial.
        if not shared or any(e.get("denied") for e in row["evidence"]):
            return 0.0
        return 0.05 * confidence * similarity

    area_share = 0.65 * confidence
    value = (1 - area_share) * base + area_share * similarity
    share, activity = work
    value = (1 - share) * value + share * activity
    if row["priority_total"]:
        priority = 0.40 * row["priority_hits"] + 0.60 * row["priority_used"]
        value = 0.70 * value + 0.30 * priority / row["priority_total"]
    if row["applied"] == 0:
        value = min(0.57, value * 0.82)
    # Compress only the bottom of the scale to reserve 0–5% for related work.
    return float(min(1.0, max(value, 0.05 + 0.5 * value)))
