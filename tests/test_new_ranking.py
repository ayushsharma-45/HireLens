"""Guard the live ranker, priorities, interface and independent review protocol."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import numpy as np
from test_app import matcher as m
from evaluation import independent as external, review_set
import matching


class Encoder:
    def encode(self, texts, **kwargs):
        return np.ones((len(texts), 1))


class Ranking(unittest.TestCase):
    def compare(self, examples, priority=None, context=None):
        docs = [
            dict(
                id=str(i),
                name=str(i),
                pages=[t],
                priorities=priority or [],
                context=context or [],
            )
            for i, t in enumerate(examples)
        ]
        with patch.object(m, "load_models", return_value=(None, None, Encoder())):
            rows, label, err = m.analyze(docs, ["Python", "SQL", "Docker"])
        self.assertEqual(label, "Hybrid", err)
        return {r["id"]: r for r in rows}

    def test_job_options(self):
        s = m.empty_state()
        m.set_job(
            s,
            "About us\nWe sell Java courses.\nRequired skills: Python, SQL.\nPreferred skills: Docker.",
            "Job",
            "text",
        )
        self.assertEqual(s["job"]["priorities"], ["Python", "SQL"])
        self.assertNotIn("Java", s["job"]["skills"])
        s["results"]["batch"] = {"rows": [{}]}
        m.process(s, "batch", dict(action="priority", skill="Docker"))
        self.assertEqual(s["job"]["priorities"], ["Python", "SQL", "Docker"])
        self.assertFalse(s["results"])
        m.process(s, "batch", dict(action="skills", values=["Python", "SQL"]))
        self.assertNotIn("Docker", s["job"]["priorities"])
        with self.assertRaises(ValueError):
            m.process(s, "batch", dict(action="priority", skill="Git"))

    def test_priority_is_effective_without_rejection(self):
        examples = [
            "Developed Python tools for 20 clients.",
            "Developed SQL tools for 20 clients.",
        ]
        for priority, first, second in [("Python", "0", "1"), ("SQL", "1", "0")]:
            rows = self.compare(examples, [priority])
            self.assertGreater(rows[first]["score"], rows[second]["score"])
            self.assertGreater(rows[second]["score"], 0.0)
            self.assertEqual(rows[first]["priority_used"], 1)

    def test_repeated_terms_and_zero_matches(self):
        a = "Built technical support systems and data reports in SQL."
        b = "Technical support systems for data reports."
        rows = self.compare(
            [a, a + "\n" + b + "\n" + b, b],
            context=["technical", "support", "systems", "data"],
        )
        self.assertAlmostEqual(rows["0"]["score"], rows["1"]["score"])
        self.assertEqual(rows["2"]["score"], 0.0)

    def test_weak_claim_cannot_replace_strong_example(self):
        example = "Built Python tools for 25 stores using automated tests."
        rows = self.compare(
            [
                "Basic Python knowledge.",
                example,
                example + "\nBasic Python knowledge.",
                "Skills: Python.",
            ]
        )
        self.assertTrue(rows["0"]["evidence"][0]["intro"])
        self.assertLess(rows["0"]["score"], rows["3"]["score"])
        self.assertLess(rows["3"]["score"], rows["1"]["score"])
        self.assertAlmostEqual(rows["1"]["score"], rows["2"]["score"])

    def test_background_terms_do_not_beat_work_examples(self):
        a = "Built Python pipelines using SQL for 12 stores.\nDeployed Docker containers for 4 services."
        b = "Skills: Python.\nI led technical teams on data projects."
        rows = self.compare(
            [a, b],
            ["Python", "SQL", "Docker"],
            ["technical", "teams", "data", "projects", "pipelines"],
        )
        self.assertGreater(rows["0"]["score"], rows["1"]["score"])

    def test_weights_and_explanations(self):
        self.assertAlmostEqual(sum(matching.weights()), 1)
        self.assertGreater(min(matching.weights()), 0)
        self.assertEqual(
            matching.weighted([1.0, 0.0, 0.0], ["A", "B", "C"], {"A"}), 0.8
        )
        self.assertEqual(matching.role_match([], ["Example"]), (0.0, 0.0))

    def test_no_lab_jargon_in_workspace(self):
        text = m.SCRIPT + (Path(m.BASE_DIR) / "frontend" / "main.jsx").read_text(
            encoding="utf8"
        )
        for term in (
            "58.03%",
            "Precision@5",
            "Original AUC",
            "cross-encoder",
            "Trial AUC",
            "TF-IDF",
        ):
            self.assertNotIn(term.casefold(), text.casefold())
        for UI in ("data-priority", "data-show-skill", "filterSkill", "Second look"):
            self.assertIn(UI, text)


class Validation(unittest.TestCase):
    def test_ties_and_impossible_jobs(self):
        self.assertAlmostEqual(external.precision([1] * 5 + [0] * 5, [0] * 10), 0.5)
        self.assertEqual(external.precision([0] * 8, [0] * 8), 0)
        x = external.summarize([(0.0, 0.0, 0.0), (0.6, 0.3, 0.6)])
        self.assertAlmostEqual(x["max_possible"], 0.3)
        self.assertAlmostEqual(x["p5"], 0.3)

    def test_missing_skills_tie_instead_of_dropping_job(self):
        items = [(str(i), "Good Fit" if i < 5 else "No Fit") for i in range(10)]
        with patch.object(external.m, "extract_job", return_value=([], [])):
            result = external.evaluate({"opening": items}, False, 0)
        self.assertEqual(result["no_skills"], 1)
        self.assertEqual(result["balanced"]["p5"], 0.5)
        self.assertEqual(result["all_good"]["jobs"], 1)

    def test_separate_ratings_require_complete_unchanged_set(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "J01"
            folder.mkdir()
            (folder / "job.txt").write_text("Required skills: Python, SQL.")
            for n in range(6):
                (folder / f"C{n}.txt").write_text(
                    f"Built Python apps for {n + 1} clients."
                )
            jobs, manifest = review_set.collect(root)
            sheet = root / "ratings.csv"
            review_set.prepare(sheet, manifest)
            with self.assertRaises(ValueError):
                review_set.ratings(sheet, manifest)
            with self.assertRaises(FileExistsError):
                review_set.prepare(sheet, manifest)
            lines = sheet.read_text(encoding="utf-8-sig").splitlines()
            sheet.write_text(
                "\n".join(
                    [lines[0]] + [s + str(int(i % 2)) for i, s in enumerate(lines[1:])]
                )
            )
            labels = review_set.ratings(sheet, manifest)
            with patch.object(m, "load_models", return_value=(None, None, Encoder())):
                result = review_set.evaluate(jobs, labels)
            self.assertEqual(result["pairs"], 6)
            self.assertAlmostEqual(result["p5"], 0.5)
            (folder / "C0.txt").write_text("A changed document")
            with self.assertRaises(ValueError):
                review_set.ratings(sheet, review_set.collect(root)[1])
            (folder / "C0.txt").write_text((folder / "C1.txt").read_text())
            with self.assertRaises(ValueError):
                review_set.collect(root)
