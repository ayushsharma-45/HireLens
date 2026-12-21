"""Single-process interactive API and stateless ATS integration."""

import asyncio
import os
import re
import secrets
import threading
import time
from contextlib import asynccontextmanager, contextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path

import learning
import review
import runs
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

import app as m

STATIC = Path(__file__).resolve().parent.parent / "frontend" / "dist"
TIMEOUT = 60 * 60


@dataclass
class Workspace:
    state: dict = field(default_factory=m.empty_state)
    page: str = "single"
    lock: threading.Lock = field(default_factory=threading.Lock)
    last: float = field(default_factory=time.monotonic)
    users: int = 0


spaces = {}
guard = threading.Lock()


def sweep():
    with guard:
        for k, v in list(spaces.items()):
            if not v.users and time.monotonic() - v.last > TIMEOUT:
                del spaces[k]


async def cleanup():
    while True:
        await asyncio.sleep(60)
        sweep()
        try:
            await asyncio.to_thread(learning.purge, m.store())
        except Exception:
            import logging

            logging.getLogger(__name__).warning("Feedback cleanup delayed.")


@asynccontextmanager
async def lifespan(api):
    learning.init(m.store())
    learning.purge(m.store())
    task = asyncio.create_task(cleanup())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        spaces.clear()


api = FastAPI(title="HireLens", version="1.0", lifespan=lifespan, redoc_url=None)
api.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=os.getenv("HIRELENS_HOSTS", "localhost,127.0.0.1,testserver").split(
        ","
    ),
)
bearer = HTTPBearer(auto_error=False)


def authorized(creds: HTTPAuthorizationCredentials | None = Depends(bearer)):
    key = os.getenv("HIRELENS_API_KEY")
    if key and (
        not creds
        or not secrets.compare_digest(creds.credentials.encode(), key.encode())
    ):
        raise HTTPException(401, "Enter the access key for this installation.")


def ats_access(access=Depends(authorized)):
    if not os.getenv("HIRELENS_API_KEY"):
        raise HTTPException(403, "Configure HIRELENS_API_KEY to enable ATS access.")
    return runs.owner_id("ats/" + os.environ["HIRELENS_API_KEY"])


@api.middleware("http")
async def limits(req: Request, call_next):
    if req.method == "POST":
        size = req.headers.get("content-length", "")
        if not size.isdigit() or len(size) > 10 or int(size) > 16 * 1024**2:
            return JSONResponse(
                {"detail": "Send a JSON body under 16 MB with Content-Length."}, 413
            )
        if req.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "Expected JSON."}, 415)
        if req.headers.get("sec-fetch-site") == "cross-site":
            return JSONResponse({"detail": "Use the app's own host."}, 403)
    res = await call_next(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    res.headers["Referrer-Policy"] = "no-referrer"
    return res


@api.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return JSONResponse(
        {"detail": "Invalid fields or size. See /docs for the accepted format."}, 422
    )


@api.exception_handler(ValueError)
async def invalid_values(req, exc):
    return JSONResponse({"detail": str(exc)[:400]}, 400)


@api.get("/", include_in_schema=False)
def root():
    return FileResponse(STATIC / "index.html")


@api.get("/assets/{file}", include_in_schema=False)
def assets(file: str):
    if file == "workspace.js":
        return Response(m.SCRIPT, media_type="text/javascript")
    if file == "workspace.css":
        return Response(m.STYLE, media_type="text/css")
    if file in ("main.js", "main.css"):
        return FileResponse(
            STATIC / file,
            media_type="text/javascript" if file.endswith(".js") else "text/css",
        )
    raise HTTPException(404)


@api.get("/health")
def health():
    return {
        "status": "ready",
        "queue": "celery" if os.getenv("MATCHER_CELERY_URL") else "local",
    }


@contextmanager
def workspace(token, create):
    if not re.fullmatch("[a-f0-9]{64}", token):
        raise HTTPException(400, "Missing workspace token.")
    with guard:
        if token not in spaces:
            if not create:
                raise HTTPException(410, "Session expired. Refresh to reconnect.")
            if len(spaces) >= 128:
                raise HTTPException(503, "Workspace capacity reached.")
            spaces[token] = Workspace()
        w = spaces[token]
        w.users += 1
    try:
        with w.lock:
            yield w
    finally:
        with guard:
            w.users -= 1
            w.last = time.monotonic()


@api.post("/api/session", dependencies=[Depends(authorized)], include_in_schema=False)
def session(cmd: dict, x_workspace: str = Header()):
    action = cmd.get("action")
    with workspace(x_workspace, action == "init") as w:
        s = w.state
        if action == "init":
            if not s.get("owner") and re.fullmatch(
                "[0-9a-f]{64}", str(cmd.get("code", ""))
            ):
                m.process(s, w.page, {"action": "connect", "code": cmd["code"]})
            return m.client_data(s, w.page)
        if not isinstance(cmd.get("eid"), str) or len(cmd["eid"]) > 100:
            raise HTTPException(400, "Invalid event.")
        if s["ack"] != cmd["eid"]:
            try:
                if action == "files" and (
                    not isinstance(cmd.get("files"), list) or len(cmd["files"]) > 24
                ):
                    raise ValueError(
                        "Send up to 24 documents per request. The uploader automatically sends more groups."
                    )
                w.page = m.process(s, w.page, cmd)
            except Exception as exc:
                s.update(
                    task=None,
                    error=str(exc)[:400]
                    if isinstance(exc, ValueError)
                    else "Unable to process this action. Check the input and server configuration.",
                )
            s["ack"] = cmd["eid"]
            s["revision"] += 1
        return m.client_data(s, w.page)


@api.post("/api/review", dependencies=[Depends(authorized)], include_in_schema=False)
def tools(cmd: dict, x_workspace: str = Header()):
    with workspace(x_workspace, False) as w:
        s = w.state
        rows = s["results"].get(s["mode"], {}).get("rows", [])
        row = m.current(s)
        if (
            not row
            or cmd.get("id") != row["id"]
            or cmd.get("revision") != s["revision"]
        ):
            raise HTTPException(409, "Results changed. Reopen this review.")
        a = cmd.get("action")
        if a == "audit":
            return review.audit(m, s, row)
        if a == "simulate":
            return review.simulate(m, s, row, str(cmd.get("example", "")))
        if a == "duplicates":
            return review.duplicates(s["docs"][s["mode"]], m.text_pages)
        if a == "rerank":
            return review.rerank(m, s, rows)
        if a == "compare":
            return review.comparison(m, s, rows)
        if a in ("feedback", "label", "train", "erase"):
            return learning.handle(m.store(), s, row, cmd)
        raise HTTPException(400, "Unknown review action.")


class Resume(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    text: str = Field(min_length=1, max_length=180000)


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    job: str = Field(min_length=1, max_length=50000)
    resumes: list[Resume] = Field(min_length=1, max_length=1000)


def prepare(req):
    skills, pending = m.extract_job(req.job)
    if not skills:
        raise ValueError("No recognized job skills. Check job text.")
    context, priorities = m.matching.job_options(req.job, skills, m.mentioned)
    job = dict(
        skills=skills,
        pending=pending,
        context=context,
        priorities=priorities,
        name="ATS",
        kind="text",
        warning="",
        text="",
    )
    if len(set(r.id for r in req.resumes)) != len(req.resumes):
        raise ValueError("Candidate IDs must be unique.")
    docs = [
        dict(
            id=r.id,
            name=r.id,
            pages=[r.text],
            context=job["context"],
            priorities=job["priorities"],
        )
        for r in req.resumes
    ]
    return job, docs


def result(job, docs, rows, warning):
    by_id = {d["id"]: d for d in docs}
    skills = job["skills"]
    records = []
    for r in rows:
        ev = r.get("evidence") or m.evidence(m.text_pages(by_id[r["id"]]), skills)
        records.append(
            dict(
                id=r["id"],
                score=r["score"],
                flags=r["flags"],
                levels={k: e["level"] for k, e in zip(skills, ev)},
            )
        )
    return dict(
        state="complete",
        mode="coverage" if warning else "hybrid",
        warning=warning,
        skills=skills,
        pending=job["pending"],
        priorities=job.get("priorities", []),
        results=records,
    )


@api.post("/v1/rank")
def rank(req: Batch, owner=Depends(ats_access)):
    """Score up to 32 extracted resumes immediately. Submit larger groups to /v1/runs."""
    if len(req.resumes) > 32:
        raise HTTPException(413, "Use /v1/runs for background scoring.")
    job, docs = prepare(req)
    rows, _, warning = m.analyze(docs, job["skills"])
    return result(job, docs, rows, warning)


@api.post("/v1/runs", status_code=202)
def queue(req: Batch, owner=Depends(ats_access)):
    """Enqueue a saved screening. Use opaque candidate IDs."""
    job, docs = prepare(req)
    return {"id": m.store().add(owner, "ATS", job, docs, m.text_pages)}


@api.get("/v1/runs/{rid}")
def status(rid: str, owner=Depends(ats_access)):
    run = next((r for r in m.store().mine(owner) if r["id"] == rid), None)
    if not run:
        raise HTTPException(404, "No such run.")
    if run["state"] != "complete":
        return run
    meta, docs, rows, warning = m.store().restore(owner, rid)
    return result(meta["job"], docs, rows, warning)


@api.delete("/v1/runs/{rid}", status_code=204)
def remove(rid: str, owner=Depends(ats_access)):
    m.store().change(owner, rid, "delete")
    return Response(status_code=204)
