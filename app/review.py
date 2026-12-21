"""Candidate-level reviews. None of these signals changes the screening result."""

import calendar
import datetime as dt
import hashlib
import os
import re
import threading
from collections import Counter, defaultdict
from functools import lru_cache

import analytics_core as core
import reading

MONTHS = {m.lower(): n for n, m in enumerate(calendar.month_abbr) if m}
MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?|0?[1-9]|1[0-2]"
DATE = rf"(?:(?:{MONTH})[\s./-]+)?(?:19|20)\d{{2}}"
SPAN = re.compile(
    rf"(?<!\w)({DATE})\s*(?:[-–—]|\bto\b)\s*({DATE}|present|now|current|ongoing|actualidad|aujourd'hui|वर्तमान)(?!\w)",
    re.I,
)
ROLE = re.compile(
    r"\b(?:engineer|intern|internship|manager|scientist|assistant|developer|architect|analyst|lead|consultant|technician|designer|officer|specialist|administrator|freelancer|associate|director|executive|programmer|researcher|coordinator|trainer|accountant|supervisor)\b",
    re.I,
)
SECTION = re.compile(
    r"^(?:(?:(?:professional|work|relevant) )?experience|employment(?: history)?|work history|education|academic(?:s| background)?|skills|certifications?|projects|summary|training|volunteering|experiencia(?: laboral)?|expérience(?: professionnelle)?|कार्य अनुभव)\s*[:\-]?$",
    re.I,
)
WORK = re.compile(
    "experience|employment|work history|experiencia|expérience|अनुभव", re.I
)
CLAIM = re.compile(
    r"\b(\d{1,2}(?:\.\d)?)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:(?:professional|work|industry|total|relevant)\s+)?experience\b",
    re.I,
)


def stamp(raw, now, end=False):
    if not raw[-4:].isdigit():
        return now, False
    year = int(raw[-4:])
    prefix = raw[:-4].strip(" ./-\t").lower()
    month = (
        (int(prefix) if prefix.isdigit() else MONTHS[prefix[:3]])
        if prefix
        else (12 if end else 1)
    )
    return (year * 12 + month - 1, not prefix)


def timeline(pages, skills, evidence, today=None):
    today = today or dt.date.today()
    now = today.year * 12 + today.month - 1
    lines = [
        (n, l.strip(" •\t"))
        for n, page in enumerate(pages, 1)
        for l in page.splitlines()
        if l.strip()
    ]
    flags = []
    roles = []
    section = ""
    for i, (page, line) in enumerate(lines):
        if SECTION.fullmatch(line):
            section = "work" if WORK.search(line) else "other"
            continue
        m = SPAN.search(line)
        if not m or section == "other":
            continue
        title = SPAN.sub("", line).strip(" ,|-–—()")
        if (
            i
            and not ROLE.search(title)
            and ROLE.search(lines[i - 1][1])
            and not SPAN.search(lines[i - 1][1])
        ):
            title = lines[i - 1][1]
        if section != "work" and not ROLE.search(title):
            continue
        start, approx1 = stamp(m[1], now)
        end, approx2 = stamp(m[2], now, True)
        if start > end or start > now:
            flags.append("Check date order or future dates on page " + str(page) + ".")
            continue
        if end > now and not (approx2 and end // 12 == today.year):
            flags.append(
                "Future end date on page " + str(page) + ". Count stops this month."
            )
        end = min(end, now)
        block = [line]
        for _, entry in lines[i + 1 : i + 24]:
            if SPAN.search(entry) or SECTION.fullmatch(entry):
                break
            block.append(entry)
        hits = evidence(["\n".join(block)], skills)
        applied = [
            s for s, e in zip(skills, hits) if e["level"] >= 2 and not e.get("conflict")
        ]
        examples = [
            x
            for x in block[1:]
            if re.search(
                r"(?i)\b(led|managed|mentored|supervised|owned|coordinated|directed|trained)\b",
                x,
            )
        ]
        roles.append(
            dict(
                title=title[:110] or "Work entry",
                page=page,
                range=m[0],
                start=start,
                end=end,
                months=end - start + 1,
                approx=approx1 or approx2,
                skills=applied,
                responsibility=examples[0][:190] if examples else "",
            )
        )
    roles.sort(key=lambda r: r["start"])
    months = set()
    relevant = set()
    overlaps = set()
    for r in roles:
        span = set(range(r["start"], r["end"] + 1))
        overlaps.update(months & span)
        months.update(span)
        if r["skills"]:
            relevant.update(span)
    if overlaps:
        flags.append(
            f"{len(overlaps)} overlapping month(s) counted once. Concurrent roles may be intentional."
        )
    if months:
        for claim in CLAIM.finditer("\n".join(pages)):
            if float(claim[1]) * 12 > len(months) + 6:
                flags.append(
                    f"“{claim[0]}” exceeds the dated history. Check for missing roles."
                )
                break
    return dict(
        roles=roles,
        months=len(months),
        relevant=len(relevant),
        overlap=len(overlaps),
        flags=flags,
    )


def audit(m, s, row):
    doc = m.find_doc(s, row["id"])
    pages = m.text_pages(doc)
    skills = s["job"]["skills"]
    report = timeline(pages, skills, m.evidence)
    flags = report["flags"]
    flags.extend(doc.get("layout_flags", []))
    if doc.get("warning"):
        flags.append(doc["warning"])
    ev = m.selected_evidence(s, row)
    conflicts = [skill for skill, e in zip(skills, ev) if e.get("conflict")]
    if conflicts:
        flags.append("Check conflicting statements about " + ", ".join(conflicts) + ".")
    text = "\n".join(pages)
    for skill in skills:
        if len(skill) < 2:
            continue
        n = len(re.findall(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", text, re.I))
        if n >= 8:
            flags.append(f"{skill} appears {n} times. Inspect the context.")
    for flag in row.get("flags", []):
        if flag != "Conflicting evidence":
            flags.append(flag)
    report.update(
        name=row["name"],
        score=row["score"],
        missing=[k for k, e in zip(skills, ev) if not e["level"]],
        applied=row["applied"],
        covered=row["covered"],
    )
    return report


def duplicates(docs, pages):
    # Bottom-k word shingles. Bound posting lists so template-heavy pools stay tractable.
    from heapq import nsmallest

    prior = defaultdict(list)
    samples = []
    pairs = []
    for i, doc in enumerate(docs):
        words = re.findall(r"\w+", "\n".join(pages(doc)).casefold())
        grams = {" ".join(g) for g in zip(words, words[1:], words[2:])}
        sample = (
            set(
                nsmallest(
                    192,
                    (
                        int.from_bytes(
                            hashlib.blake2b(g.encode(), digest_size=8).digest(), "big"
                        )
                        for g in grams
                    ),
                )
            )
            if len(grams) >= 12
            else set()
        )
        counts = Counter(j for key in sample for j in prior[key])
        for j, n in counts.most_common(30):
            if n / max(1, len(sample) + len(samples[j]) - n) >= 0.70:
                pairs.append(
                    dict(
                        left=docs[j]["name"],
                        right=doc["name"],
                        similarity=n / (len(sample) + len(samples[j]) - n),
                    )
                )
                if len(pairs) >= 100:
                    return dict(pairs=pairs, truncated=True)
        for key in sample:
            if len(prior[key]) < 30:
                prior[key].append(i)
        samples.append(sample)
    return dict(pairs=pairs, truncated=False)


def simulate(m, s, row, example):
    example = example.strip()
    if not 6 <= len(example) <= 900:
        raise ValueError("Enter a hypothetical example of 6 to 900 characters.")
    doc = m.find_doc(s, row["id"])
    pages = m.text_pages(doc)
    docs = [
        dict(
            id=k,
            name="Scenario",
            pages=pages + extra,
            context=s["job"].get("context"),
            priorities=s["job"].get("priorities"),
        )
        for k, extra in (("original", []), ("scenario", [example]))
    ]
    bundle = s["results"][s["mode"]]
    skills = s["job"]["skills"]
    both, label, issue = m.analyze(docs, skills, coverage_reason=bundle["message"])
    if issue and not bundle["message"]:
        raise ValueError("The original model is unavailable. Retry when it is loaded.")
    data = {r["id"]: r for r in both}
    a, b = data["original"], data["scenario"]
    if abs(a["score"] - row["score"]) > 0.0005:
        raise ValueError("The model has changed. Screen this resume again first.")
    changes = [
        dict(skill=k, before=x["level"], after=y["level"])
        for k, x, y in zip(skills, a["evidence"], b["evidence"])
        if x["level"] != y["level"]
    ]
    return dict(original=row["score"], scenario=b["score"], mode=label, changes=changes)


model_lock = threading.Lock()


@lru_cache(maxsize=1)
def cross_model():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(
        os.getenv("HIRELENS_CROSS_MODEL") or "cross-encoder/ms-marco-MiniLM-L-6-v2",
        max_length=384,
        device="cpu",
        trust_remote_code=False,
    )


def rerank(m, s, rows):
    import numpy as np

    query = (
        "Experience applying "
        + ", ".join(s["job"]["skills"])
        + ". "
        + " ".join(s["job"].get("context", []))
    )
    result = []
    pairs = []
    indexes = []
    for i, row in enumerate(rows[:20]):
        ev = m.selected_evidence(s, row)
        quotes = list(
            dict.fromkeys(
                reading.normalize(x["quote"])
                for x in ev
                if x["level"] >= 2
                and not x.get("conflict")
                and not core.PROTECTED.search(x["quote"])
            )
        )
        result.append(
            dict(
                rank=i + 1,
                name=row["name"],
                score=row["score"],
                joint=None,
                preview=row["score"],
                example=quotes[0] if quotes else "",
            )
        )
        if quotes:
            pairs.append((query, " ".join(quotes)[:2400]))
            indexes.append(i)
    if not pairs:
        raise ValueError("No applied skill examples to compare.")
    try:
        import torch

        with model_lock:
            scores = cross_model().predict(
                pairs,
                batch_size=8,
                activation_fct=torch.nn.Sigmoid(),
                show_progress_bar=False,
            )
        if not np.isfinite(scores).all():
            raise ValueError
    except Exception as e:
        raise ValueError(
            "Second look is unavailable. Check your connection and try again. Your ranking is unchanged."
        ) from e
    for i, x in zip(indexes, scores):
        result[i]["joint"] = float(x)
    for item in result:
        item["preview"] = 0.8 * item["score"] + 0.2 * (item["joint"] or 0)
    return sorted(result, key=lambda x: -x["preview"])


def comparison(m, s, rows):
    choices = s["compare"] or [r["id"] for r in rows[:2]]
    selected = [next(r for r in rows if r["id"] == k) for k in choices]
    evidence = [m.selected_evidence(s, r) for r in selected]
    differences = []
    for i, skill in enumerate(s["job"]["skills"]):
        levels = [e[i]["level"] for e in evidence]
        if len(set(levels)) > 1:
            differences.append(
                dict(
                    skill=skill, levels=levels, quotes=[e[i]["quote"] for e in evidence]
                )
            )
    return dict(
        candidates=[
            {k: r[k] for k in ("name", "score", "covered", "applied", "support")}
            for r in selected
        ],
        differences=differences,
    )


class StaleReview(ValueError):
    """The selected candidate or result changed after a dialog opened."""


def dispatch(m, s, cmd):
    """Shared review actions for the Streamlit and FastAPI clients."""
    import learning

    rows = s["results"].get(s["mode"], {}).get("rows", [])
    row = m.current(s)
    if (
        not isinstance(cmd, dict)
        or not row
        or cmd.get("id") != row["id"]
        or cmd.get("revision") != s["revision"]
    ):
        raise StaleReview("Results changed. Reopen this review.")
    a = cmd.get("action")
    if a == "audit":
        return audit(m, s, row)
    if a == "simulate":
        return simulate(m, s, row, str(cmd.get("example", "")))
    if a == "duplicates":
        return duplicates(s["docs"][s["mode"]], m.text_pages)
    if a == "rerank":
        return rerank(m, s, rows)
    if a == "compare":
        return comparison(m, s, rows)
    if a in ("feedback", "label", "train", "erase"):
        return learning.handle(m.store(), s, row, cmd)
    raise ValueError("Unknown review action.")
