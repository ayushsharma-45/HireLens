"""Bounded job vocabulary. Names, dates, credentials and free-form tokens are never features."""

import re
import analytics_core as core

TERMS = set(
    """performance continuous teams technical engineer development senior engineering scalable systems lead analytical communication data secure collaborative insights threats cloud manager models product security integrate strategic business defense deployment strategies quality design architect cyber operational software network optimize monitoring developing backend managing optimizing collaboration administrator reliability delivery interactive precision analyst designing developer devices science risk project services collaborate platforms integrating infrastructures statistics automated standards embedded electrical implementing solving availability analytics frontend operations deployment pipelines testing infrastructure integration optimization strategy automation maintenance architecture governance reporting leadership scaling debugging management deployment architecture storage distributed modeling validation manufacturing research""".split()
)


def concepts(text, job=False):
    result = set()
    skip = False
    for line in re.split(r"[\n•]+|(?<=[.!?])\s+", text):
        line = line.strip()
        if job:
            if re.match(
                r"(?i)^(about (us|the company)|company (profile|overview)|benefits|how to apply|perks|what we offer)\b",
                line,
            ):
                skip = True
            if re.match(
                r"(?i)^(about the role|job description|requirements|responsibilities|qualifications|skills|what you|your |required|preferred|role |you will|we are looking)",
                line,
            ):
                skip = False
            if skip:
                continue
        elif len(line.split()) < 5:
            continue
        positive = core.positive(line)
        result.update(TERMS.intersection(re.findall(r"\b[a-z]+\b", positive.lower())))
    return result


import json
from pathlib import Path

WEIGHTS = json.loads(Path(__file__).with_name("role_weights.json").read_text())


def select(text, skills):
    return sorted((concepts(text, True) & WEIGHTS.keys()) - {s.lower() for s in skills})


def adjust(base, terms, text):
    terms = set(terms) & WEIGHTS.keys()
    if not terms or not base:
        return base, []
    hits = concepts(text) & terms
    alpha = min(0.5, len(terms) / 8)
    score = sum(WEIGHTS[t] for t in hits) / sum(WEIGHTS[t] for t in terms)
    return (1 - alpha) * base + alpha * score, sorted(hits)
