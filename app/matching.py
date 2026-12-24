"""Independent score for each resume. Only allowlisted work terms enter the encoder.
No filenames, applicant identifiers, employment dates or feedback are inputs.
"""

import json
import re
from pathlib import Path
from functools import lru_cache
import analytics_core as core
import reading
import role_context as rc
import work_match

# Work vocabulary supplements the editable skill list for semantic matching.
EXTRA = set(
    """
account accountant accounting accounts administration administrative advertising algorithms
analysis android application applications artificial assistant assurance attorney audit automotive
banking benefits billing branch brand branding budgets campaigns care cash catering center chain
chef civil claims classroom client clients clinical collections communications compensation
compliance computer computing construction consulting content contractor contracts control cooking
coordinator counsel creative credit culinary curriculum customer customers cybersecurity dashboards
database databases dental designer designs desktop digital dining director distribution
documentation ecommerce editor education electronics emergency employment energy enterprise
environmental equipment events experience facilities finance financial food forecasting frameworks
fullstack graphics hardware health healthcare helpdesk hiring hospital hospitality hotel human
industrial industry information inspection instruction instructional instrumentation insurance
intelligence interface interfaces interviewing inventory investments ios journalism kitchen
laboratory law leads learning ledger legal lending linux litigation loans logistics machine
machinery market marketing materials mathematics mechanical media medical medication merchandising
mobile mortgage networking networks nurse nursing office onboarding partnerships patient patients
payable payments payroll personnel pharmaceutical pharmacy physician planning plant plumbing policy
portfolio predictive procurement production products professor programmer programming projects
purchasing queries quota receivable reconciliation records recruiter recruiting recruitment
regulatory relations repair resources restaurant restaurants retail revenue safety sales scheduling
scientist securities sell selling server servers service shipping solutions staffing statements
statistical store stores structural students supply support system talent tax taxes teacher
teaching technician technology teller therapy training transactions transport treasury treatment
troubleshooting usability vendor virtualization warehouse web windows wireless writer writing
""".split()
)
WORK = rc.TERMS | EXTRA
# Very broad words may help the meaning of phrases but should not count as rare skills.
BROAD = set(
    "manager work management systems technical communication teams collaboration product project development engineering engineer analyst senior lead continuous performance quality solutions service services design applications team business operations support production customers clients administration planning professional".split()
)
TOKEN = re.compile(r"[a-z]{3,}")
BASIC = re.compile(
    r"\b(?:basic(?!\s+(?:authentication|access|income|needs|rate|pay|salary))|basics|rudimentary|introductory|beginner|novice|limited (?:experience|knowledge|exposure|background)|initial exposure|just learning)\b",
    re.I,
)
IGNORE = re.compile(
    r"\b(?:visual basic|(?:beyond|from|more than|not just) (?:the )?basics?|not limited)\b",
    re.I,
)
SPLIT = re.compile(r"\s+(?:although|while|whereas|but|though|however)\s+|[,;•|]", re.I)
SKIP = re.compile(
    r"^(?:about (?:us|our company|the company)|company (?:profile|overview)|benefits|who we are|how to apply|perks|what we offer|equal opportunity|compensation)\b",
    re.I,
)
START = re.compile(
    r"^(?:job (?:title|description|summary)|responsibilities|about (?:the|this) role|qualifications|skills|required|must.have|requirements|preferred|you will|role |what you|key skills|duties|what we need|we are looking|your role|what we.re looking)",
    re.I,
)
MUST = re.compile(
    r"\b(?:must(?:[- ]have)?|mandatory|required|essential|minimum qualifications|requirements|compulsory)\b",
    re.I,
)
PLUS = re.compile(
    r"\b(?:optional|preferred|nice[- ]to[- ]have|desirable|bonus|a plus|good to have|would be helpful)\b",
    re.I,
)
ACTION = re.compile(
    r"\b(?:addressed|administered|analysed|analyzed|architected|audited|authored|automated|built|cared|collaborated|conducted|configured|coordinated|created|delivered|deployed|designed|developed|devised|engineered|enhanced|established|evaluated|executed|facilitated|implemented|improved|increased|installed|integrated|launched|led|maintained|managed|migrated|monitored|negotiated|operated|optimized|orchestrated|organized|oversaw|performed|planned|prepared|presented|processed|produced|provided|recruited|reduced|reported|resolved|shipped|sold|spearheaded|streamlined|supervised|supported|taught|tested|trained|treated|used|wrote)\b",
    re.I,
)


def statements(text):
    skip = False
    for x in re.split(r"[\n•]+|(?<=[.!?])\s+", reading.normalize(text)):
        x = x.strip(" \t-–:")
        if not x:
            continue
        if SKIP.match(x):
            skip = True
        if START.match(x):
            skip = False
        if not skip:
            yield x


def job_options(text, skills, mention):
    words = {}
    required = set()
    mode = False
    for x in statements(text):
        if PLUS.search(x):
            mode = False
        elif MUST.search(x) and not re.search(r"\bnot required\b", x, re.I):
            mode = True
        elif START.match(x):
            mode = False
        positive = core.positive(x)
        if mode:
            required.update(mention(positive))
        for term in TOKEN.findall(positive.casefold()):
            if term in WORK:
                words.setdefault(term, None)
    # Only approved work words are retained, never whole sentences.
    terms = [x for x in words if x not in {s.lower() for s in skills}][:36]
    return terms, [s for s in skills if s in required]


def applied_intro(line, name, mention):
    if not BASIC.search(line):
        return False
    for clause in SPLIT.split(IGNORE.sub("", line)):
        if name not in mention(clause):
            continue
        for mark in BASIC.finditer(clause):
            left = clause[: mark.start()].strip()
            right = clause[mark.end() :].strip()
            if name in mention(" ".join(right.split()[:5])) and not re.search(
                r"\b(?:via|using|for|through|advanced|expert|extensive|strong)\b",
                right[:35],
                re.I,
            ):
                return True
            if not right or re.match(r"(?:level|knowledge|skills?)\b", right, re.I):
                if name in mention(" ".join(left.split()[-4:])):
                    return True
    return False


def evidence_value(hit):
    if hit.get("intro"):
        return 0.12
    return (0, 0.34, 0.84, 1)[hit["level"]] * (0.65 if hit.get("conflict") else 1)


def terms_for(pages, mention):
    found = {}
    used = set()
    skillset = {}
    for _, line in core.units(pages):
        line = core.positive(reading.normalize(line))
        if not line:
            continue
        tokens = TOKEN.findall(line.lower())
        hits = [t for t in tokens if t in WORK]
        for t in hits:
            found.setdefault(t, None)
        if (
            len(line.split()) >= 5
            and ACTION.search(line)
            and not BASIC.search(IGNORE.sub("", line))
        ):
            used.update(hits)
        for s in mention(line):
            skillset.setdefault(s, None)
    topics = list(dict.fromkeys(list(skillset)[:45] + list(found)[:80]))
    return set(found), used, tuple(topics)


def weighted(values, skills, must):
    if not must or len(must) == len(skills):
        return sum(values) / len(values)
    # At least 80% of the skill component comes from must-haves.
    a = [v for s, v in zip(skills, values) if s in must]
    b = [v for s, v in zip(skills, values) if s not in must]
    if not a or not b:
        return sum(values) / len(values)
    share = max(0.80, len(a) / len(values))
    return share * sum(a) / len(a) + (1 - share) * sum(b) / len(b)


def vectorize(encoder, strings):
    import numpy as np

    vectors = encoder.encode(
        strings, normalize_embeddings=True, show_progress_bar=False, batch_size=32
    )
    if not np.isfinite(vectors).all():
        raise ValueError("Invalid vectors")
    return vectors


def features(rows, docs, skills, encoder, mention, profiles=None):
    import numpy as np

    terms = docs[0].get("context") or []
    must = set(docs[0].get("priorities") or []) & set(skills)
    if profiles is None:
        profiles = [terms_for(doc["pages"], mention) for doc in docs]
    query = ", ".join(skills + list(terms))
    embeddings = vectorize(encoder, [query] + [", ".join(t) for _, _, t in profiles])
    vectors = embeddings[1:] @ embeddings[0]
    out = []
    wt = {t: (0.35 if t in BROAD else 1.0) for t in terms}
    total = sum(wt.values())
    for row, (seen, applied, text), sim in zip(rows, profiles, vectors):
        evidence = row["evidence"]
        hit = [t for t in terms if t in seen]
        row["context_hits"] = hit
        strength = weighted([evidence_value(e) for e in evidence], skills, must)
        cover = weighted([float(e["level"] > 0) for e in evidence], skills, must)
        role = sum(wt[t] for t in hit) / total if total else strength
        tasks = sum(wt[t] for t in hit if t in applied) / total if total else strength
        row["priority_hits"] = sum(
            1 for s, e in zip(skills, evidence) if s in must and e["level"]
        )
        row["priority_used"] = sum(
            1 for s, e in zip(skills, evidence) if s in must and e["level"] >= 2
        )
        row["priority_total"] = len(must)
        row["base_score"] = strength
        semantic = float(np.clip((float(sim) - 0.10) / 0.85, 0, 1)) if text else 0.0
        out.append([semantic, strength, cover, role, tasks])
    return np.array(out)


@lru_cache(maxsize=1)
def weights():
    return json.loads(Path(__file__).with_name("ranking_weights.json").read_text())[
        "weights"
    ]


def role_match(terms, pages):
    # Reuse the positive work vocabulary learned from the separate training set.
    # Gradually reduce its influence when few of the role's terms have support.
    terms = set(terms)
    supported = terms & rc.WEIGHTS.keys()
    if not supported:
        return 0.0, 0.0
    share = 0.5 * min(1.0, len(supported) / 8, 2 * len(supported) / len(terms))
    hits = rc.concepts("\n".join(pages)) & supported
    value = sum(rc.WEIGHTS[t] for t in hits) / sum(rc.WEIGHTS[t] for t in supported)
    return share, value


def score(row, vec, w, role=(0.0, 0.0)):
    if not row["covered"]:
        return 0.0
    value = sum(x * y for x, y in zip(vec, w))
    share, context = role
    value = (1 - share) * value + share * context
    if row["priority_total"]:
        n = row["priority_total"]
        value = (
            0.54 * value
            + 0.46 * (row["priority_hits"] * 0.40 + row["priority_used"] * 0.60) / n
        )
    if row["applied"] == 0:
        value = min(0.57, value * 0.82)
    return float(min(1, max(0, value)))


def rank_v3(rows, docs, skills, encoder, mention):
    mat = features(rows, docs, skills, encoder, mention)
    for row, vec, doc in zip(rows, mat, docs):
        role = role_match(doc.get("context") or [], doc["pages"])
        row["score"] = score(row, vec, weights(), role)


def rank(rows, docs, skills, encoder, mention):
    profiles = [terms_for(doc["pages"], mention) for doc in docs]
    mat = features(rows, docs, skills, encoder, mention, profiles)
    context = docs[0].get("context") or []
    job = work_match.profile([*skills, *context])
    share = work_match.training_support(skills, context)
    for row, vec, doc, (_, used, topics) in zip(rows, mat, docs, profiles):
        sentences = rc.concepts("\n".join(doc["pages"]))
        work = work_match.work_score(context, sentences, used, share)
        alignment = work_match.related(job, work_match.profile(topics))
        row["work_areas"] = alignment[2]
        base = sum(x * y for x, y in zip(vec, weights()))
        row["score"] = work_match.combine(row, base, work, alignment)
