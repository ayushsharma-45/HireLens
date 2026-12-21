"""Regression tests for Community Cloud's entry point and review commands."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import app as m


class StreamlitReviewTests(unittest.TestCase):
    def setUp(self):
        self.state = s = m.empty_state()
        m.process(s, "single", {"action": "sample"})
        with patch.object(m, "hybrid_scores", side_effect=RuntimeError):
            page = m.process(s, "batch", {"action": "run"})
            while s["task"]:
                page = m.process(
                    s,
                    "batch",
                    {"action": "scoreMore", "offset": len(s["task"]["rows"])},
                )
        self.assertEqual(page, "ranking")
        self.row = m.current(s)

    def ask(self, action, **kw):
        cmd = dict(action=action, id=self.row["id"], revision=self.state["revision"])
        cmd.update(kw)
        value = m.review_reply(self.state, {"eid": "request-123", "request": cmd})
        self.assertEqual(value["eid"], "request-123")
        return value

    def test_local_bundle(self):
        self.assertTrue((ROOT / "streamlit_app.py").is_file())
        source = m.streamlit_script()
        self.assertIn("HireLensReviews.attach", source)
        self.assertNotIn("/* STREAMLIT_REVIEWS */", source)
        self.assertNotIn('fetch("/api/', source)
        self.assertNotIn("HireLensReviews.attach", m.SCRIPT)

    def test_review_actions_leave_ranking_intact(self):
        original = self.row["score"]
        self.assertEqual(self.ask("audit")["value"]["score"], original)
        result = self.ask(
            "simulate", example="Built Python pipelines to process 1500 orders."
        )["value"]
        self.assertEqual(result["original"], original)
        self.assertIn("pairs", self.ask("duplicates")["value"])
        self.assertEqual(len(self.ask("compare")["value"]["candidates"]), 2)
        self.assertEqual(m.current(self.state)["score"], original)

    def test_reject_stale_candidate_and_version(self):
        for fields in ({"id": "different"}, {"revision": -1}):
            reply = self.ask("audit", **fields)
            self.assertIn("Results changed", reply["error"])
            self.assertNotIn("value", reply)

    def test_no_demo_feedback_or_internal_error_details(self):
        with patch.object(m, "store", return_value=None):
            self.assertIn("Connect", self.ask("feedback")["error"])
            self.state["owner"] = "test"
            self.assertIn("Sample data", self.ask("feedback")["error"])
        with patch.object(
            m.review, "dispatch", side_effect=RuntimeError("private detail")
        ):
            self.assertNotIn("private detail", self.ask("rerank")["error"])
