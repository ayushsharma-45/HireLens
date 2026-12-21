"""Deterministic resume evidence rules. No external services."""

import re

# Preserve physical page numbers while joining wrapped clauses.
NEG = re.compile(
    r"\b(?:no\s+(?:(?:prior|professional|practical|hands.on|direct|production|real.world|working|previous|relevant|actual|commercial)\s+)*(?:(?:experience|work|knowledge|exposure|proficiency|background|familiarity|practice|training)(?:\s+(?:of|in|with|using|on|to))?\s+)?|without\s+(?:any\s+)?(?:experience\s+(?:with|in)\s+)?|(?:never|not)\s+(?:(?:yet|personally|directly|previously)\s+)?(?:use[d]?|work(?:ed)? with|deploy(?:ed)?|learn(?:ed|t)?|familiar with|experienced (?:in|with)|proficient in|trained in|fluent in|skilled in|exposed to|built with|know|have (?:any )?(?:experience|knowledge|exposure) (?:with|in|of|to))\s+|(?:don.t|do not|didn.t|cannot|can.t)\s+(?:know|use|work with)\s+|lack(?:s|ing)?\s+(?:experience (?:with|in) )?)",
    re.I,
)
END_NEG = re.compile(
    r"\b(?:no(?:\s+(?:prior|hands.on|practical|professional))?(?:\s+experience)?|experience (?:in|with|of)|never (?:used|worked with)|not (?:fluent in|proficient in|familiar with)|without|no exposure to|no knowledge of)\s*$",
    re.I,
)
CONT = re.compile(
    r"(?:\b(?:using|in|with|by|via|and|on|for|from|or|fluent|experience|machine|power|data|not|never|to|of)|,)\s*$",
    re.I,
)
PROTECTED = re.compile(
    r"\b(?:e-?mail|address|phone|mobile|nationality|gender|age|marital status|religion|date of birth|dob|hobbies|passport|pronouns|school|college|university|institute|academy|linkedin|github\.com|citizenship)\b|@|https?://|\+?\d[\d() -]{8,}\d",
    re.I,
)
BREAK = re.compile(
    r"^(?:experience|education|skills|languages|qualifications|certifications|summary|profile|projects|selected projects|technical skills|employment history|work experience)(?:\s*:|$)",
    re.I,
)


def units(pages):
    for i, page in enumerate(pages, 1):
        merged = []
        for raw in page.splitlines():
            line = " ".join(raw.split()).strip()
            if not line:
                continue
            bullet = bool(re.match(r"^[-•▪●]\s*", line))
            line = line.strip(" •–▪●-")
            if not line:
                continue
            old = merged[-1] if merged else ""
            join = (
                old
                and not bullet
                and len(old) < 540
                and not BREAK.match(line)
                and not BREAK.match(old)
                and (
                    END_NEG.search(old)
                    or CONT.search(old)
                    or (
                        not re.search(r"[.!?:;]$", old)
                        and len(old.split()) >= 5
                        and (
                            line[0].islower() or (len(old) >= 48 and not line.isupper())
                        )
                    )
                )
            )
            if join:
                merged[-1] = old + " " + line
            else:
                merged.append(line)
        for line in merged:
            for part in re.split(
                r"(?<=[.!?;])\s+|[•▪]|\s+(?:but|however|though|instead)\s+",
                line,
                flags=re.I,
            ):
                part = part.strip(" ,")
                if part:
                    yield i, part


# A trailing qualification can apply to a single item in a comma-separated list.
POST_NEG = re.compile(
    r"(?:\s*[:–—-]\s*|\s+)(?:no (?:prior |hands-on )?(?:experience|exposure|knowledge)|never used|not (?:used|fluent|proficient)|none)[.!]?$",
    re.I,
)


def split_evidence(line):
    suffix = POST_NEG.search(line)
    if suffix:
        head = line[: suffix.start()]
        cut = max(head.rfind(","), head.rfind("|")) + 1
        return head[:cut].strip(" ,|"), head[cut:].strip()
    m = NEG.search(line)
    if not m:
        return line, ""
    if re.match(
        r"(?:downtime|outages?|failures?|errors?|incidents?|delays?|data loss|performance loss|issues?)\b",
        line[m.end() :],
        re.I,
    ):
        return line, ""
    rest = re.split(
        r",\s*(?=(?:I\s+)?(?:built|used|trained|developed|implemented|designed|deployed|proficient|skilled)\b)",
        line[m.end() :],
        maxsplit=1,
        flags=re.I,
    )
    clean = (line[: m.start()] + " " + (rest[1] if len(rest) > 1 else "")).strip(" ,")
    denied = rest[0]
    if re.search(r"fluent in\s*$", m.group(0), re.I):
        denied = "Fluent " + denied
    return clean, denied


def positive(line):
    return split_evidence(line)[0]


def canonical_text(pages, skills, ev):
    """Score one positive example per skill. Lists add a canonical term at most once."""
    examples = {}
    listed = set()
    for skill, hit in zip(skills, ev):
        if hit["level"] == 0:
            continue
        if hit["level"] == 1:
            listed.add(skill)
            continue
        phrase = positive(hit["quote"])
        if PROTECTED.search(phrase):
            listed.add(skill)
            continue
        normalized = " ".join(phrase.split()).strip(" .,;").casefold()
        normalized = re.sub(
            r"\b([\w+#.]+)(?:[,\s|]+\1\b){2,}", r"\1", normalized, flags=re.I
        )
        examples[normalized] = True
    return ". ".join(sorted(examples) + [", ".join(sorted(listed))]).strip(". ")


def context_flags(pages, ev, skills):
    text = "\n".join(pages)
    lines = [s.lower().strip() for s in text.splitlines() if len(s.strip()) >= 10]
    repeated = len(lines) - len(set(lines))
    count = max(
        (
            len(re.findall(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", text, re.I))
            for skill in skills
            if len(skill) > 1
        ),
        default=0,
    )
    flags = []
    if repeated >= 2 or count >= 8:
        flags.append("Repeated terms")
    if any(x.get("conflict") for x in ev):
        flags.append("Conflicting evidence")
    if any(x.get("denied") for x in ev):
        flags.append("Explicit exclusion")
    if any(x["level"] for x in ev) and not any(x["level"] >= 2 for x in ev):
        flags.append("List only")
    if len(text.split()) < 22 or any(not p.strip() for p in pages):
        flags.append("Limited text")
    return flags
