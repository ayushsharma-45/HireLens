"""Scope, transparency and split checks for work-area matching."""

import unittest
from unittest.mock import patch

import numpy as np
from evaluation import fit_work, independent
from test_app import matcher as m
from test_new_ranking import Encoder

work = m.matching.work_match


class WorkAreas(unittest.TestCase):
    def screen(self, *texts, **options):
        docs = [
            {
                "id": str(n),
                "name": "Resume",
                "pages": [text],
                "context": options.get("context", []),
                "priorities": [],
            }
            for n, text in enumerate(texts)
        ]
        with patch.object(m, "load_models", return_value=(None, None, Encoder())):
            rows, label, err = m.analyze(docs, ["PostgreSQL", "MySQL"])
        self.assertEqual(label, "Hybrid", err)
        return {r["position"]: r for r in rows}

    def test_related_only_is_bounded_and_never_creates_skill_credit(self):
        rows = self.screen(
            "Built queries for Oracle databases using SQL.",
            "Skills: MySQL",
            "I taught reading in a classroom.",
            "Built queries for Oracle databases using SQL.\nNo experience with MySQL.",
        )
        self.assertIn("Databases", m.review_row(rows[0])["work_areas"])
        self.assertLess(0, rows[0]["score"])
        self.assertLessEqual(rows[0]["score"], 0.05)
        self.assertEqual(rows[0]["covered"], 0)
        self.assertEqual(rows[0]["applied"], 0)
        self.assertGreater(rows[1]["score"], rows[0]["score"])
        self.assertEqual(rows[2]["score"], 0)
        self.assertEqual(rows[3]["score"], 0)
        self.assertTrue(rows[3]["evidence"][1]["denied"])

    def test_score_independent_of_other_candidates_and_repetition(self):
        a = "Used MySQL to write queries for databases."
        alone = self.screen(a)[0]
        batch = self.screen("PostgreSQL", a, a + "\n" + a)
        for n in (1, 2):
            self.assertAlmostEqual(alone["score"], batch[n]["score"])
        self.assertEqual(work.profile(["SQL"] * 8), work.profile(["sql"]))

    def test_only_selected_context_and_training_terms_can_contribute(self):
        self.assertEqual(work.training_support(["Payroll"], ["ledger"]), 0)
        self.assertEqual(work.work_score([], {"cloud"}, {"cloud"}, 0.7), (0, 0))
        with patch.object(
            work, "model", return_value={"weights": {"testing": [0.1, 0.3]}}
        ):
            share, value = work.work_score(["testing"] * 4, set(), {"testing"}, 0.7)
            self.assertAlmostEqual(value, 0.75)
            self.assertAlmostEqual(share, 0.7 / 8)
        self.assertLessEqual(work.training_support([], ["cloud"] * 50), 0.70)

    def test_model_schema_and_frozen_split(self):
        model = work.model()
        self.assertEqual(model["splits"], ["train", "dev"])
        self.assertEqual((model["jobs"], model["pairs"]), (330, 3302))
        self.assertEqual(len(model["profiles"]), 22)
        self.assertTrue(set(model["weights"]) <= m.matching.WORK)
        self.assertTrue(
            all(min(v) >= 0 and max(v) > 0 for v in model["weights"].values())
        )
        allowed = m.matching.WORK | {v.casefold() for v in m.ALIASES.values()}
        self.assertTrue(all(group <= allowed for group in work.areas().values()))

    def test_training_never_extracts_test_rows(self):
        job = {"job_title": "Example"}
        records = [("train", job, []), ("dev", job, []), ("test", None, None)]
        x = np.zeros((2, len(m.matching.WORK) * 2))
        x[0, 0] = 1
        features = (x, np.array([1, 0]), set())
        with patch.object(fit_work, "features", return_value=features) as extract:
            self.assertEqual(fit_work.train(records)["jobs"], 1)
            self.assertEqual(fit_work.train(records, refit=True)["jobs"], 2)
            self.assertEqual(extract.call_count, 3)

    def test_paired_evaluation_keeps_a_job_without_skills(self):
        data = [(str(i), "Good Fit" if i < 5 else "No Fit") for i in range(10)]
        with patch.object(independent.m, "extract_job", return_value=([], [])):
            report = independent.evaluate({"opening": data}, False, 0, compare_v3=True)
        self.assertEqual(report["v3_balanced_p5"], 0.5)
        self.assertEqual(report["paired_vs_v3"]["precision_at_5"]["ties"], 1)
