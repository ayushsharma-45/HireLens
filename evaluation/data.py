"""Verified, in-memory adapter for the published job–resume mappings."""

import hashlib
import io
import json
import re
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

REPO = "helenaceovic/Multiview-Job-Resume-Matching-with-Contrastive-Learning"
COMMIT = "aecf57b0a91a73e5f0657710c6a2050141e08d0c"
DIGESTS = {
    "jobs": "996e4a4600f0d0e6af835b53bce63993132ddc2fbe1525b2e62a14ba11df110c",
    "resumes": "b29d4570f4fa1fc8d8f15fd08fb302d9b4a952555c75be4da3df2d91b2422321",
    "job_resume_mapping": "a8f11994c53f2447e63a5632b4a5013b18093413d4bfd381f3b9e15e9ae7b9c8",
}
LIMIT = 16 * 1024 * 1024


def source(archive=None):
    if archive is not None:
        return Path(archive)
    url = f"https://codeload.github.com/{REPO}/zip/{COMMIT}"
    try:
        with urlopen(
            Request(url, headers={"User-Agent": "ResumeMatcher-evaluation"}), timeout=60
        ) as r:
            data = r.read(LIMIT + 1)
    except OSError:
        # Some networks block the zip host. Verify the same three files in read().
        result = io.BytesIO()
        with zipfile.ZipFile(result, "w") as z:
            for name in DIGESTS:
                raw = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/dataset/{name}.json"
                with urlopen(
                    Request(raw, headers={"User-Agent": "HireLens-evaluation"}),
                    timeout=60,
                ) as r:
                    part = r.read(LIMIT + 1)
                if len(part) > LIMIT:
                    raise ValueError("Unexpected dataset file size")
                z.writestr(f"verified/dataset/{name}.json", part)
        result.seek(0)
        return result
    if len(data) > LIMIT:
        raise ValueError("Unexpected archive size")
    return io.BytesIO(data)


def read(archive=None):
    tables = {}
    with zipfile.ZipFile(source(archive)) as z:
        for name, digest in DIGESTS.items():
            files = [
                f for f in z.infolist() if f.filename.endswith(f"/dataset/{name}.json")
            ]
            if len(files) != 1 or files[0].file_size > LIMIT:
                raise ValueError(f"Unexpected archive entry for {name}")
            b = z.read(files[0])
            if hashlib.sha256(b).hexdigest() != digest:
                raise ValueError(f"Dataset mismatch for {name}. Use commit {COMMIT}.")
            tables[name] = json.loads(b)
    return prepare(**tables)


def content(v):
    if isinstance(v, dict):
        return "\n".join(content(t) for t in v.values() if t)
    return (v or "").strip()


def plain_cv(cv):
    # These seven fields are described in section IV-A of the source paper.
    keys = (
        "about_me",
        "work_experience",
        "projects",
        "skills",
        "education",
        "certificates",
        "languages",
    )
    return "\n".join(content(cv.get(k)) for k in keys if cv.get(k))


def key(value):
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


def assign(jobs):
    groups = defaultdict(list)
    for j in jobs:
        groups[j["job_title"], j["role_level"]].append(j["job_id"])
    parts = {}
    for ids in groups.values():
        if len(ids) != 6:
            raise ValueError("Expected six jobs per title and level")
        for i, jid in enumerate(sorted(ids, key=lambda x: key(f"hr-v1/{x}"))):
            parts[jid] = ("train", "train", "train", "train", "dev", "test")[i]
    return parts


def unique(rows, field):
    indexed = {v[field]: v for v in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"Duplicate {field}")
    return indexed


def prepare(jobs, resumes, job_resume_mapping):
    by_job, by_cv = unique(jobs, "job_id"), unique(resumes, "cv_id")
    parts = assign(jobs)
    pools = defaultdict(list)
    seen_ids, seen_texts, seen_jobs = set(), set(), set()
    for j in jobs:
        normalized = re.sub(r"\W+", "", j["text"].casefold())
        if not normalized or normalized in seen_jobs:
            raise ValueError("Duplicate or blank JD")
        seen_jobs.add(normalized)
    for row in job_resume_mapping:
        jid, cid, y = row["job_id"], row["cv_id"], row["is_good_fit"]
        if jid not in by_job or cid not in by_cv or cid in seen_ids or y not in (0, 1):
            raise ValueError("Bad mapping, repeated CV or invalid label")
        cv = plain_cv(by_cv[cid])
        normalized = re.sub(r"\W+", "", cv.casefold())
        if not normalized or normalized in seen_texts:
            raise ValueError("Duplicate or blank resume")
        seen_texts.add(normalized)
        seen_ids.add(cid)
        pools[jid].append((cid, cv, y, content(by_cv[cid].get("work_experience"))))
    if set(pools) != set(by_job) or seen_ids != set(by_cv):
        raise ValueError("Unmapped source records")
    for jid, group in pools.items():
        if len(group) not in (10, 11) or sum(r[2] for r in group) != 5:
            raise ValueError("Unexpected label distribution")
        group.sort(key=lambda r: key(f"cv-v1/{r[0]}"))
    return [(parts[jid], by_job[jid], pools[jid]) for jid in sorted(by_job)]
