"""Owner-scoped encrypted jobs. Workers use leases and store one group per commit."""

import hashlib, json, os, secrets, sqlite3, time, threading, zlib
from pathlib import Path
from contextlib import contextmanager
from cryptography.fernet import Fernet, InvalidToken


def owner_id(value):
    return hashlib.sha256(("matcher-owner:" + value).encode()).hexdigest()


def authenticate(st):
    if os.getenv("MATCHER_AUTH", "device") == "device":
        return None
    if os.getenv("MATCHER_AUTH") != "oidc":
        st.error("Set MATCHER_AUTH to oidc or device.")
        st.stop()
    if not st.user.is_logged_in:
        st.subheader("Resume Matcher")
        if st.button("Sign in to your workspace", type="primary"):
            st.login()
        st.stop()
    allowed = {
        x.strip().casefold()
        for x in os.getenv("MATCHER_ALLOWED_EMAILS", "").split(",")
        if x.strip()
    }
    email = str(st.user.get("email", "")).casefold()
    if (
        not st.user.get("sub")
        or email not in allowed
        or st.user.get("email_verified") is not True
    ):
        st.error("Access requires a verified email on the workspace allowlist.")
        if st.button("Sign out"):
            st.logout()
        st.stop()
    return owner_id(str(st.user.get("iss", "")) + "/" + str(st.user["sub"]))


def data_dir():
    root = Path(os.environ.get("MATCHER_DATA_DIR", Path.home() / ".resume-matcher"))
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    return root


def local_key():
    path = data_dir() / "workspace.key"
    if not path.exists():
        key = Fernet.generate_key()
        try:
            with os.fdopen(
                os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
            ) as writer:
                writer.write(key)
        except FileExistsError:
            pass
    return path.read_bytes()


class Store:
    def __init__(self):
        self.url = os.getenv("MATCHER_DATABASE_URL", "")
        key = os.getenv("MATCHER_DATA_KEY")
        if self.url and not key:
            raise ValueError(
                "PostgreSQL requires MATCHER_DATA_KEY on the app and worker."
            )
        self.cipher = Fernet(key.encode() if key else local_key())
        self.path = None if self.url else str(data_dir() / "runs.sqlite3")
        self.ttl = max(1, int(os.getenv("MATCHER_RETENTION_HOURS", "24"))) * 3600
        with self.db(True) as q:
            if self.url:
                q("SELECT pg_advisory_xact_lock(43195418)")
            q("""CREATE TABLE IF NOT EXISTS matcher_runs(
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, created BIGINT NOT NULL, expires BIGINT NOT NULL,
                state TEXT NOT NULL, total INTEGER NOT NULL, completed INTEGER NOT NULL, meta TEXT NOT NULL,
                lease TEXT NOT NULL, until_at BIGINT NOT NULL, fallback TEXT NOT NULL)""")
            q("""CREATE TABLE IF NOT EXISTS matcher_parts(
                run_id TEXT REFERENCES matcher_runs(id) ON DELETE CASCADE, start_at INTEGER NOT NULL,
                docs TEXT NOT NULL, outcome TEXT, PRIMARY KEY(run_id,start_at))""")
            q(
                "CREATE INDEX IF NOT EXISTS matcher_by_owner ON matcher_runs(owner,created)"
            )
            q("CREATE INDEX IF NOT EXISTS matcher_work ON matcher_runs(state,until_at)")

    @contextmanager
    def db(self, write=False):
        if self.url:
            import psycopg

            db = psycopg.connect(self.url, connect_timeout=8)
        else:
            db = sqlite3.connect(self.path, timeout=12)
            db.execute("PRAGMA foreign_keys=ON")
        try:
            if write and not self.url:
                db.execute("BEGIN IMMEDIATE")
            yield lambda sql, params=(): db.execute(
                sql.replace("?", "%s") if self.url else sql, params
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def pack(self, value):
        return self.cipher.encrypt(
            zlib.compress(json.dumps(value, ensure_ascii=False).encode(), 3)
        ).decode()

    def unpack(self, value):
        try:
            return json.loads(zlib.decompress(self.cipher.decrypt(value.encode())))
        except InvalidToken:
            raise ValueError(
                "Unable to read this run. Check the server data key."
            ) from None

    def add(self, owner, title, job, docs, pages, demo=False):
        if not owner or not job or not job["skills"] or not docs:
            raise ValueError(
                "Connect your workspace, load role skills and add resumes."
            )
        rid = secrets.token_hex(16)
        now = int(time.time())
        meta = self.pack(dict(title=title[:72], job=dict(job, text=""), demo=demo))
        with self.db(True) as q:
            q(
                "INSERT INTO matcher_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    rid,
                    owner,
                    now,
                    now + self.ttl,
                    "waiting",
                    len(docs),
                    0,
                    meta,
                    "",
                    0,
                    "",
                ),
            )
            for start in range(0, len(docs), 32):
                group = [
                    dict(
                        id=d["id"],
                        name=d["name"],
                        pages=pages(d),
                        number=d.get("number", i),
                        word=bool(d.get("word")),
                        layout_flags=d.get("layout_flags", []),
                        pdf_hash=d.get("pdf_hash"),
                        warning=d.get("warning", ""),
                    )
                    for i, d in enumerate(docs[start : start + 32], start + 1)
                ]
                q(
                    "INSERT INTO matcher_parts VALUES(?,?,?,NULL)",
                    (rid, start, self.pack(group)),
                )
        if os.getenv("MATCHER_CELERY_URL"):
            from jobs import notify

            notify()
        return rid

    def mine(self, owner):
        if not owner:
            return []
        with self.db() as q:
            rows = q(
                "SELECT id,created,expires,state,total,completed,meta,fallback FROM matcher_runs WHERE owner=? AND expires>? ORDER BY created DESC",
                (owner, int(time.time())),
            ).fetchall()
        return [
            dict(
                id=rid,
                created=t,
                expires=e,
                state=state,
                total=n,
                done=k,
                title=self.unpack(meta)["title"],
                coverage=bool(f),
            )
            for rid, t, e, state, n, k, meta, f in rows
        ]

    def change(self, owner, rid, action):
        with self.db(True) as q:
            if action == "delete":
                q("DELETE FROM matcher_runs WHERE id=? AND owner=?", (rid, owner))
            elif action == "cancel":
                q(
                    "UPDATE matcher_runs SET state='stopped',lease='' WHERE id=? AND owner=? AND state IN ('waiting','working')",
                    (rid, owner),
                )
            elif action == "resume":
                q(
                    "UPDATE matcher_runs SET state='waiting',lease='',until_at=0 WHERE id=? AND owner=? AND state IN ('failed','stopped') AND expires>?",
                    (rid, owner, int(time.time())),
                )
            else:
                raise ValueError("Unknown run action.")

        if action == "resume" and os.getenv("MATCHER_CELERY_URL"):
            from jobs import notify

            notify()

    def once(self, analyze):
        lease = secrets.token_hex(16)
        now = int(time.time())
        with self.db(True) as q:
            q("DELETE FROM matcher_runs WHERE expires<=?", (now,))
            query = "SELECT id,meta,completed,total,fallback FROM matcher_runs WHERE state='waiting' OR (state='working' AND until_at<=?) ORDER BY created LIMIT 1"
            row = q(
                query + (" FOR UPDATE SKIP LOCKED" if self.url else ""), (now,)
            ).fetchone()
            if not row:
                return False
            rid, meta, start, total, fallback = row
            q(
                "UPDATE matcher_runs SET state='working',lease=?,until_at=? WHERE id=?",
                (lease, now + 360, rid),
            )
            docs = q(
                "SELECT docs FROM matcher_parts WHERE run_id=? AND start_at=?",
                (rid, start),
            ).fetchone()[0]
        try:
            batch = self.unpack(docs)
            job = self.unpack(meta)["job"]
            for item in batch:
                item["context"] = job.get("context")
                item["priorities"] = job.get("priorities")
            rows, _, cause = analyze(batch, job["skills"], coverage_reason=fallback)
            if len(rows) != len(batch):
                raise RuntimeError("Partial group")
            for r in rows:
                r["position"] += start
                r["levels"] = "".join(str(e["level"]) for e in r.pop("evidence"))
            done = start + len(batch)
            output = self.pack(rows)
            with self.db(True) as q:
                if q(
                    "UPDATE matcher_runs SET state=?,completed=?,fallback=?,lease='',until_at=0 WHERE id=? AND lease=? AND state='working'",
                    (
                        "complete" if done == total else "waiting",
                        done,
                        cause,
                        rid,
                        lease,
                    ),
                ).rowcount:
                    q(
                        "UPDATE matcher_parts SET outcome=? WHERE run_id=? AND start_at=?",
                        (output, rid, start),
                    )
        except Exception:
            with self.db(True) as q:
                q(
                    "UPDATE matcher_runs SET state='failed',lease='' WHERE id=? AND lease=?",
                    (rid, lease),
                )
            return False
        return True

    def restore(self, owner, rid):
        with self.db() as q:
            rec = q(
                "SELECT meta,fallback,total FROM matcher_runs WHERE id=? AND owner=? AND state='complete' AND expires>?",
                (rid, owner, int(time.time())),
            ).fetchone()
            if not rec:
                raise ValueError("This run is unavailable or still processing.")
            meta, fallback, total = rec
            docs = []
            rows = []
            for a, b in q(
                "SELECT docs,outcome FROM matcher_parts WHERE run_id=? ORDER BY start_at",
                (rid,),
            ):
                for doc in self.unpack(a):
                    doc.setdefault("number", len(docs) + 1)
                    pages = doc.pop("pages")
                    doc.update(
                        count=len(pages),
                        packed=zlib.compress(json.dumps(pages).encode(), 3),
                    )
                    docs.append(doc)
                rows.extend(self.unpack(b))
        if len(rows) != total:
            raise ValueError("Saved run is incomplete.")
        if fallback:
            for r in rows:
                r["score"] = r["coverage"]
                for field in ("semantic", "keyword", "xgb", "factor"):
                    r.pop(field, None)
        rows.sort(key=lambda x: (-x["score"], x["position"]))
        return self.unpack(meta), docs, rows, fallback


def serve(store, analyze):
    while True:
        try:
            if not store.once(analyze):
                time.sleep(2)
        except Exception:
            time.sleep(10)


def start(analyze):
    store = Store()
    if (
        not os.getenv("MATCHER_CELERY_URL")
        and os.environ.get("MATCHER_EXTERNAL_WORKER") != "1"
    ):
        threading.Thread(
            target=serve, args=(store, analyze), daemon=True, name="screening-queue"
        ).start()
    return store
