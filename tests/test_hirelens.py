import datetime as dt
import os
import shutil
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pymupdf
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import learning
import review
import runs
import service

import app as m


class Reading(unittest.TestCase):
    def test_supported_headings(self):
        for text in (
            "हमारे बारे में: Java\nआवश्यक कौशल: पायथन, मशीन लर्निंग, एसक्यूएल",
            "Sobre nosotros: Java\nHabilidades requeridas: Python, aprendizaje automático, SQL",
            "À propos de nous: Java\nCompétences requises: Python, apprentissage automatique, SQL",
        ):
            self.assertEqual(
                m.extract_job(text)[0], ["Python", "Machine learning", "SQL"]
            )

    def test_original_and_denial(self):
        for text in [
            "पायथन का उपयोग करके डेटा मॉडल बनाया।",
            "Desarrollé una API usando Python para la tienda.",
            "Créé un modèle avec Python pour six magasins.",
        ]:
            hit = m.evidence([text], ["Python"])[0]
            self.assertGreaterEqual(hit["level"], 2)
            self.assertEqual(hit["quote"], text)
        for text in [
            "पायथन का अनुभव नहीं है",
            "Sin experiencia en Python",
            "Sans expérience en Python",
        ]:
            self.assertTrue(m.evidence([text], ["Python"])[0]["denied"])

    def test_pdf_layout(self):
        with pymupdf.open() as d:
            p = d.new_page()
            p.insert_text((60, 80), "Python and SQL")
            p.insert_text((60, 100), "Python Python", color=(1, 1, 1))
            p.insert_text((60, 130), "Some OCR text", render_mode=3)
            flags = []
            m.pdf_pages(d.tobytes(), "resume", flags)
        self.assertTrue(any("Near-white" in f for f in flags))
        self.assertTrue(any("Invisible" in f for f in flags))

    @unittest.skipUnless(shutil.which("tesseract"), "Tesseract is optional")
    def test_real_scan(self):
        with pymupdf.open() as original, pymupdf.open() as scan:
            source = original.new_page()
            source.insert_text(
                (60, 70), "Required skills: Python, Docker and SQL.", fontsize=20
            )
            picture = source.get_pixmap(matrix=pymupdf.Matrix(2, 2)).tobytes("png")
            page = scan.new_page()
            page.insert_image(page.rect, stream=picture)
            pages, warning = m.pdf_pages(scan.tobytes(), "job description")
        self.assertIn("OCR", warning)
        self.assertIn("Python", pages[0])

    def test_duplicate_similarity(self):
        body = " ".join("word" + str(i) for i in range(80))
        docs = [
            dict(name=k, pages=[t])
            for k, t in (("abc", body), ("xyz", body + " test"), ("other", "developer"))
        ]
        result = review.duplicates(docs, m.text_pages)
        self.assertEqual(len(result["pairs"]), 1)
        self.assertGreater(result["pairs"][0]["similarity"], 0.95)

    def test_work_months(self):
        text = (
            "10 years of experience\nExperience\nAnalyst | Jan 2020 - Dec 2021\nBuilt Python models for 50 stores.\n"
            "Senior engineer | Jan 2021 – May 2023\nManaged 7 teams of developers.\nEducation\nB.Tech 2016 - 2020"
        )
        r = review.timeline([text], ["Python"], m.evidence)
        self.assertEqual((r["months"], r["relevant"], r["overlap"]), (41, 24, 12))
        self.assertIn("Managed", r["roles"][-1]["responsibility"])
        self.assertIn("exceeds", " ".join(r["flags"]))

    def test_present_and_bad_dates(self):
        text = "Experience\nEngineer | 02/2024 - present\nNo experience with Python.\nAnalyst | 2023-2020"
        r = review.timeline([text], ["Python"], m.evidence, dt.date(2024, 5, 1))
        self.assertEqual((r["months"], r["relevant"]), (4, 0))
        self.assertIn("date order", str(r["flags"]))

    def test_role_context_deduplicates(self):
        t = "Built reliable software systems for scalable data analytics."
        terms = m.rc.select(t, [])
        self.assertGreater(len(terms), 0)
        self.assertEqual(
            m.rc.adjust(0.4, terms, t), m.rc.adjust(0.4, terms * 2, (t + "\n") * 10)
        )


class TemporaryRun(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(
            os.environ,
            dict(
                MATCHER_DATABASE_URL="",
                MATCHER_CELERY_URL="",
                MATCHER_DATA_DIR=folder.name,
                MATCHER_EXTERNAL_WORKER="1",
                HIRELENS_API_KEY="test",
            ),
        )
        env.start()
        self.addCleanup(env.stop)
        self.db = runs.Store()
        self.store = patch.object(m, "store", return_value=self.db)
        self.store.start()
        self.addCleanup(self.store.stop)
        learning.init(self.db)


class Feedback(TemporaryRun):
    def test_training_versions_and_separation(self):
        for n in range(42):
            x = (n % 2) * 0.70 + 0.1
            label = learning.LABELS[n % 2] if n < 40 else learning.LABELS[2]
            learning.save(
                self.db,
                "one",
                str(n // 20),
                str(n),
                dict(score=x, coverage=x, applied=n % 2, support=x),
                1,
                label,
            )
        samples = learning.records(self.db, "one")
        a = learning.run(self.db, "one", samples)
        b = learning.run(self.db, "one", samples)
        self.assertEqual((a["count"], a["test"]), (20, 20))
        self.assertTrue(min(a["weights"]) >= 0)
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual(len(learning.versions(self.db, "one")), 2)
        self.assertEqual(learning.versions(self.db, "other"), [])
        self.assertEqual(learning.records(self.db, "other"), [])

    def test_review_can_be_replaced_and_erased(self):
        s = dict(owner="one", job={"skills": ["Python"]})
        row = dict(id="id", coverage=1, applied=1, support=1, score=1)
        for label in learning.LABELS:
            info = learning.handle(self.db, s, row, dict(action="label", label=label))
            self.assertEqual(info["count"] + info["deferred"], 1)
        self.assertEqual(info["deferred"], 1)
        with self.assertRaises(ValueError):
            learning.handle(self.db, s, row, dict(action="train"))
        learning.handle(self.db, s, row, dict(action="erase"))
        self.assertFalse(learning.records(self.db, "one"))

    def test_no_resumes_shared_between_splits(self):
        samples = [
            dict(
                role=j,
                person=i,
                x=[0, 1, 0],
                baseline=0.5,
                label=learning.LABELS[i % 2],
            )
            for j in range(2)
            for i in range(20)
        ]
        with self.assertRaisesRegex(ValueError, "separate test role"):
            learning.train(samples)


class Integration(TemporaryRun):
    def setUp(self):
        super().setUp()
        self.client = TestClient(service.api)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.h = {"Authorization": "Bearer test", "X-Workspace": "1" * 64}
        self.batch = {
            "job": "Skills: Python and SQL",
            "resumes": [
                dict(id="id1", text="Built Python applications using SQL for 56 users.")
            ],
        }

    def test_api_guards(self):
        self.assertEqual(self.client.post("/v1/rank", json=self.batch).status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/session", headers={"Authorization": "Bearer test"}, json={}
            ).status_code,
            422,
        )
        with patch.dict(os.environ, {"HIRELENS_API_KEY": ""}):
            self.assertEqual(
                self.client.post("/v1/rank", json=self.batch).status_code, 403
            )
        repeated = dict(self.batch, resumes=self.batch["resumes"] * 2)
        self.assertEqual(
            self.client.post("/v1/rank", headers=self.h, json=repeated).status_code, 400
        )

    def test_queued_gateway(self):
        res = self.client.post("/v1/runs", json=self.batch, headers=self.h)
        self.assertEqual(res.status_code, 202)
        path = "/v1/runs/" + res.json()["id"]
        self.assertEqual(
            self.client.get(path, headers=self.h).json()["state"], "waiting"
        )
        with patch.object(m, "hybrid_scores", side_effect=RuntimeError):
            self.assertTrue(self.db.once(m.analyze))
            result = self.client.get(path, headers=self.h).json()
            self.assertEqual(result["mode"], "coverage")
            self.assertEqual(result["results"][0]["id"], "id1")
            self.assertEqual(
                self.client.post("/v1/rank", headers=self.h, json=self.batch).json(),
                result,
            )
        self.assertEqual(self.client.delete(path, headers=self.h).status_code, 204)
        self.assertEqual(self.client.get(path, headers=self.h).status_code, 404)

    def test_interactive(self):
        def send(action, **extra):
            return self.client.post(
                "/api/session",
                headers=self.h,
                json=dict(action=action, eid=action, **extra),
            ).json()

        send("init")
        send("sample")
        with patch.object(m, "hybrid_scores", side_effect=RuntimeError):
            state = send("run")
            while state["progress"]:
                state = self.client.post(
                    "/api/session",
                    headers=self.h,
                    json=dict(
                        action="scoreMore",
                        eid=str(state["revision"]),
                        offset=state["progress"]["done"],
                    ),
                ).json()
        self.assertEqual(state["page"], "ranking")
        original = state["bundle"]["rows"][0]["score"]

        def get(action, **extra):
            return self.client.post(
                "/api/review",
                headers=self.h,
                json=dict(
                    action=action,
                    id=state["selected"],
                    revision=state["revision"],
                    **extra,
                ),
            )

        self.assertEqual(
            get("simulate", example="Built Python services for 500 users.").json()[
                "original"
            ],
            original,
        )
        self.assertEqual(get("audit").json()["score"], original)
        self.assertEqual(get("feedback").status_code, 400)
        self.assertEqual(get("compare").status_code, 200)
        self.assertEqual(
            self.client.post(
                "/api/review",
                json={},
                headers=dict(self.h, **{"X-Workspace": "2" * 64}),
            ).status_code,
            410,
        )
        send("reset")
        self.assertEqual(get("audit").status_code, 409)
