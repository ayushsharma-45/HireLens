import unittest
from test_app import matcher as m
from unittest.mock import patch


class ContextTests(unittest.TestCase):
    def test_context_does_not_rescue_zero(self):
        self.assertEqual(
            m.rc.adjust(0, ["cloud"], "I built a cloud based service"), (0, [])
        )

    def test_repeat_and_direction(self):
        args = (0.6, ["cloud", "systems", "backend", "quality"])
        phrase = "Built cloud services for thousands of customers."
        base = m.rc.adjust(*args, "")
        hit = m.rc.adjust(*args, phrase)
        self.assertGreater(hit[0], base[0])
        self.assertEqual(hit, m.rc.adjust(*args, phrase + " " + phrase))
        self.assertEqual(
            base, m.rc.adjust(*args, "No experience with cloud or systems development.")
        )
        self.assertEqual(
            hit,
            m.rc.adjust(
                *args, phrase + "\nUnrelated marketing and sales targets were met."
            ),
        )

    def test_opt_out(self):
        s = m.empty_state()
        m.process(
            s,
            "batch",
            dict(
                action="job",
                text="About us\nCloud teams and security\nRequirements: Python and backend development",
            ),
        )
        self.assertIn("backend", s["job"]["context"])
        self.assertNotIn("cloud", s["job"]["context"])
        m.process(s, "batch", dict(action="removeContext", term="backend"))
        self.assertNotIn("backend", s["job"]["context"])
        m.process(s, "batch", dict(action="removeContext", term=""))
        self.assertEqual(s["job"]["context"], [])

    def test_model_uses_context_and_fallback_does_not(self):
        docs = [
            dict(
                id="a",
                name="a",
                pages=["Built Python cloud services for customers."],
                context=["cloud"],
            )
        ]

        def fake(rows, *_):
            rows[0]["score"] = 0.5

        with patch.object(m, "hybrid_scores", side_effect=fake):
            rows, _, _ = m.analyze(docs, ["Python"])
            self.assertEqual(rows[0]["score"], 0.5625)
            rows, _, _ = m.analyze(docs, ["Python"], "offline")
            self.assertEqual(rows[0]["score"], 1)
