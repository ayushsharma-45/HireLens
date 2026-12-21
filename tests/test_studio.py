"""Offline regression tests. The verify.py command also exercises the real models."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_app import matcher as m, make_pdf, upload


def coverage(docs, skills, coverage_reason=""):
    return original_analyze(docs, skills, "Test mode")


original_analyze = m.analyze


class EvidenceTests(unittest.TestCase):
    def test_negation_and_reflow(self):
        for text in (
            "No prior experience with\nDocker.",
            "Docker: no experience.",
            "I did not use Docker.",
            "I am not experienced with Docker.",
            "No exposure to Docker.",
            "I have never used Docker.",
        ):
            with self.subTest(text=text):
                hit = m.evidence([text + "\nSkills: Docker, SQL"], ["Docker"])[0]
                self.assertEqual(hit["level"], 0)
                self.assertTrue(hit["denied"])
        a, b = m.evidence(
            ["No experience with Docker, but I used Python for report generation."],
            ["Docker", "Python"],
        )
        self.assertEqual(a["level"], 0)
        self.assertGreaterEqual(b["level"], 2)
        self.assertTrue(
            m.evidence(["Not fluent in English."], ["Fluent English"])[0]["denied"]
        )

    def test_contradictions_and_repeated_lists(self):
        skills = ["Docker", "SQL"]
        e = m.evidence(
            [
                "No prior experience with Docker.\nBuilt a Docker container for reporting."
            ],
            skills,
        )
        self.assertTrue(e[0]["conflict"])
        self.assertIn("Conflicting evidence", m.core.context_flags([], e, skills))
        pages = ["Docker, SQL\n" * 20]
        hit = m.evidence(pages, skills)
        self.assertEqual(m.core.canonical_text(pages, skills, hit), "Docker, SQL")
        self.assertIn("Repeated terms", m.core.context_flags(pages, hit, skills))
        self.assertEqual(
            m.evidence(["Used SQL to move reports with no downtime."], ["SQL"])[0][
                "level"
            ],
            3,
        )

    def test_fixture_skill_sets(self):
        import csv

        folder = Path(__file__).resolve().parents[1] / "examples"
        with (folder / "Expected_skills.csv").open(encoding="utf-8-sig") as f:
            records = list(csv.DictReader(f))
        self.assertEqual(len(records), 16)
        for rec in records:
            code = "ML" if rec["Role"].startswith("Machine") else "DA"
            jd = m.pdf_pages(
                (folder / "01_JDs" / f"{code}_Job_Description.pdf").read_bytes(), "JD"
            )[0]
            skills, pending = m.extract_job("\n".join(jd))
            self.assertEqual(len(skills), 8)
            pages = m.pdf_pages(
                (
                    folder
                    / "02_Resumes"
                    / (rec["Candidate"].replace(" ", "_") + ".pdf")
                ).read_bytes(),
                "CV",
            )[0]
            self.assertEqual(
                {s for s, e in zip(skills, m.evidence(pages, skills)) if e["level"]},
                set(rec["Expected skills"].split(", ")) - {"None"},
            )


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.state = m.empty_state()
        self.cv = upload(
            "Confidential Name.pdf",
            make_pdf(
                "Confidential Name\nUsed Python to clean product data for 500 orders.\nNo experience with Docker."
            ),
        )
        self.cmd("skills", values=["Python", "Docker"])
        self.cmd(
            "files",
            files=[
                self.cv,
                upload(
                    "Other.pdf",
                    make_pdf(
                        "Other\nSkills: Python, Kubernetes, SQL\n3 years experience"
                    ),
                ),
            ],
        )
        mock = patch.object(m, "analyze", side_effect=coverage)
        self.scorer = mock.start()
        self.addCleanup(mock.stop)
        dest = self.cmd("run")
        while dest == "batch":
            dest = self.cmd("scoreMore", offset=len(self.state["task"]["rows"]))
        self.assertEqual(dest, "ranking")

    def cmd(self, action, **data):
        return m.process(self.state, "batch", dict(action=action, **data))

    def test_pdf_review(self):
        m.process(self.state, "evidence", dict(action="source", skill=0, file=self.cv))
        image = m.client_data(self.state, "evidence")["preview"]
        self.assertTrue(image["marked"])
        self.assertTrue(image["image"].startswith("iVBOR"))
        with self.assertRaises(ValueError):
            m.process(
                self.state,
                "evidence",
                dict(
                    action="source",
                    skill=0,
                    file=upload("x.pdf", make_pdf("Other file")),
                ),
            )
        self.assertIsNone(self.state["preview"])

    def test_import_checks_account(self):
        repo = dict(
            name="example", language="Python", private=False, owner={"login": "example"}
        )
        self.cmd("browserCheck", username="example", repos=[repo], imported=True)
        self.assertEqual(
            m.client_data(self.state, "github")["git"]["repos"][0]["hits"][0]["skill"],
            "Python",
        )
        with self.assertRaises(ValueError):
            self.cmd("browserCheck", username="other", repos=[repo], imported=True)

    def test_questions_are_read_only(self):
        before = m.current(self.state)["score"]
        data = m.client_data(self.state, "interview")
        self.assertEqual(len(data["questions"]), 2)
        self.assertIn("Python", data["questions"][0]["question"])
        self.assertEqual(m.current(self.state)["score"], before)
        self.assertNotIn("ratings", data)

    def test_hr_routes_only(self):
        self.assertEqual(
            set(m.TITLES),
            {
                "single",
                "batch",
                "evidence",
                "ranking",
                "interview",
                "github",
                "runs",
                "compare",
            },
        )
        for dest in ("lab", "roles", "simulation", "quality", "stress"):
            with self.assertRaises(ValueError):
                self.cmd("go", dest=dest)
        self.assertNotIn("checks", self.state["job"])

    def test_older_scores_expose_only_recruiting_fields(self):
        row = m.current(self.state)
        row.update(xgb=0.71, keyword=0.7, ms={"score": 41}, challenger=0.2)
        for page in ("ranking", "evidence", "interview", "compare"):
            visible = m.client_data(self.state, page)["bundle"]["rows"][0]
            self.assertTrue(
                set(visible).isdisjoint({"xgb", "keyword", "ms", "challenger"})
            )
            self.assertEqual(visible["score"], row["score"])

    def test_single_and_batch_can_coexist(self):
        m.process(self.state, "single", dict(action="files", files=[self.cv]))
        m.process(self.state, "single", dict(action="run"))
        for page in ("ranking", "single", "runs"):
            self.assertTrue(m.client_data(self.state, page)["singleReady"])
        self.cmd("go", dest="ranking")
        self.assertEqual(self.state["mode"], "batch")
        self.cmd("go", dest="evidence", single=True)
        self.assertEqual(self.state["mode"], "single")
        self.assertEqual(
            len(m.client_data(self.state, "evidence")["bundle"]["rows"]), 1
        )

    def test_auth_allows_only_verified_identities(self):
        class User(dict):
            is_logged_in = True

        class Fake:
            user = User(
                email="hr@example.org", email_verified=True, sub="100", iss="test"
            )

            def error(self, t):
                pass

            def button(self, t):
                return False

            def stop(self):
                raise RuntimeError("blocked")

        with patch.dict(
            os.environ, MATCHER_AUTH="oidc", MATCHER_ALLOWED_EMAILS="hr@example.org"
        ):
            stub = Fake()
            self.assertEqual(m.runs.authenticate(stub), m.runs.owner_id("test/100"))
            stub.user["email_verified"] = False
            with self.assertRaises(RuntimeError):
                m.runs.authenticate(stub)


class SavedRunTests(unittest.TestCase):
    def test_ownership_checkpoints_and_deletion(self):
        with (
            tempfile.TemporaryDirectory() as root,
            patch.dict(
                os.environ,
                MATCHER_DATA_DIR=root,
                MATCHER_DATABASE_URL="",
                MATCHER_DATA_KEY="",
            ),
        ):
            db = m.runs.Store()
            data = [
                dict(id=str(i), name="Confidential candidate", pages=["Python SQL"])
                for i in range(35)
            ]
            rid = db.add(
                "owner",
                "Personal role",
                dict(skills=["Python"], text="Sensitive job text"),
                data,
                m.text_pages,
            )
            self.assertNotIn(b"Confidential candidate", Path(db.path).read_bytes())
            self.assertEqual(db.mine("other"), [])
            self.assertTrue(db.once(coverage))
            self.assertEqual(db.mine("owner")[0]["done"], 32)
            db.change("owner", rid, "cancel")
            self.assertFalse(db.once(coverage))
            db.change("owner", rid, "resume")
            self.assertTrue(db.once(coverage))
            with self.assertRaises(ValueError):
                db.restore("other", rid)
            db.change("other", rid, "delete")
            meta, docs, rows, reason = m.runs.Store().restore("owner", rid)
            self.assertEqual(meta["job"]["text"], "")
            self.assertEqual(len(docs), len(rows))
            self.assertEqual(len(rows), 35)
            self.assertTrue(reason)
            db.change("owner", rid, "delete")
            self.assertEqual(db.mine("owner"), [])

    def test_expiry(self):
        with (
            tempfile.TemporaryDirectory() as root,
            patch.dict(
                os.environ,
                MATCHER_DATA_DIR=root,
                MATCHER_DATABASE_URL="",
                MATCHER_DATA_KEY="",
            ),
        ):
            db = m.runs.Store()
            db.add(
                "owner",
                "Role",
                dict(skills=["Python"]),
                [dict(id="0", name="one", pages=["Python"])],
                m.text_pages,
            )
            with db.db(True) as q:
                q("UPDATE matcher_runs SET expires=1")
            self.assertEqual(db.mine("owner"), [])
            self.assertFalse(db.once(coverage))
            with db.db() as q:
                self.assertEqual(
                    q("SELECT COUNT(*) FROM matcher_parts").fetchone()[0], 0
                )
