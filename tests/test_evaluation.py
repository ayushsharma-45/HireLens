"""Local checks for the report. No model download, candidate file or network needed."""

import io
import itertools
import math
import unittest
import zipfile
from unittest.mock import patch

import numpy as np
from sklearn.metrics import ndcg_score

from evaluation import data, experiment, metrics, scoring


class RankingTests(unittest.TestCase):
    def test_perfect_and_reversed(self):
        labels = [1] * 5 + [0] * 5
        self.assertEqual(metrics.top_k(labels, labels), (1, 1, 1))
        self.assertEqual(metrics.top_k(labels, labels[::-1]), (0, 0, 0))

    def test_random_tie(self):
        np.testing.assert_allclose(metrics.top_k([0, 1] * 5, [1] * 10), [0.5] * 3)
        p, r, n = metrics.top_k([1, 0, 0, 0, 0, 0, 0, 1], [1] * 8)
        self.assertEqual((p, r), (0.25, 0.625))
        self.assertTrue(0 < n < 1)

    def test_cutoff_tie_matches_all_permutations_and_sklearn(self):
        y = [1, 0, 1, 0, 1, 0, 1]
        scores = [8, 7, 6, 3, 3, 3, 3]
        v = metrics.top_k(y, scores)
        nd = ndcg_score(np.array([y]), np.array([scores]), k=5, ignore_ties=False)
        self.assertAlmostEqual(v[2], nd)
        expected = np.mean(
            [
                metrics.top_k(y[:3] + list(s), list(range(7, 0, -1)))
                for s in itertools.permutations(y[3:])
            ],
            axis=0,
        )
        np.testing.assert_allclose(v, expected)
        np.testing.assert_allclose(v, metrics.top_k(y[::-1], scores[::-1]))

    def test_invalid_data_stops(self):
        for y, s in [
            ([1] * 4, [1] * 4),
            ([1] * 5, [1]),
            ([1] * 5, [math.nan] * 5),
            ([0] * 5, [1] * 5),
            ([0, 0, 0, 0, 2], [2] * 5),
        ]:
            with self.assertRaises(ValueError):
                metrics.top_k(y, s)

    def test_bootstrap_pairs(self):
        x = np.array([[0.5, 0.5, 0.3], [0.7, 0.7, 0.5]])
        r = metrics.comparison(x + 0.1, x)
        self.assertEqual(r, metrics.comparison(x + 0.1, x))
        for v in r.values():
            np.testing.assert_allclose(v["ci95"], [0.1, 0.1])
            self.assertEqual(v["wins"], 2)

    def test_split_independent_of_order(self):
        jobs = [dict(job_id=i, job_title="Role", role_level="Senior") for i in range(6)]
        a = data.assign(jobs)
        self.assertEqual(a, data.assign(jobs[::-1]))
        self.assertEqual(sorted(a.values()), ["dev", "test"] + ["train"] * 4)

    def test_fit_boundary(self):
        with self.assertRaises(ValueError):
            experiment.train([{"split": "test"}])
        with self.assertRaises(ValueError):
            experiment.should_train([{"split": "test"}])
        with self.assertRaises(ValueError):
            experiment.predict(None, [{"split": "train"}])

    def test_private_or_unlisted_fields_excluded(self):
        self.assertEqual(
            data.plain_cv(
                {
                    "cv_id": 50,
                    "name": "Example",
                    "other": "extra",
                    "work_experience": {"1": "C++", "2": "SQL"},
                    "education": None,
                }
            ),
            "C++\nSQL",
        )

    def test_keyword_boundaries(self):
        self.assertEqual(
            scoring.tokens("C++ C# .NET Node.js [ORG] [DATE] 2024 the"),
            ["c++", "c#", ".net", "node.js"],
        )
        self.assertEqual(scoring.overlap({"java"}, scoring.tokens("JavaScript")), 0.0)

    def test_missing_skills_and_fallback(self):
        job = dict(job_title="Role", job_id=1, role_level="Senior", text=".")
        pool = [(3, "Example", 1, "Example")]
        with patch.object(scoring.matcher, "extract_job", return_value=([], [])):
            self.assertNotIn("features", scoring.extract("test", job, pool))
        with (
            patch.object(scoring.matcher, "extract_job", return_value=(["SQL"], [])),
            patch.object(
                scoring.matcher,
                "analyze",
                return_value=([], "Coverage only", "offline"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "offline"):
                scoring.extract("test", job, pool)

    def test_unverified_download_rejected(self):
        buff = io.BytesIO()
        with zipfile.ZipFile(buff, "w") as z:
            z.writestr("src/dataset/jobs.json", b"[]")
        with patch.object(data, "source", return_value=buff):
            with self.assertRaisesRegex(ValueError, "mismatch"):
                data.read()

    def test_bad_mapping_rejected(self):
        jobs = [
            dict(job_id=i, job_title="Role", role_level="Mid", text=f"JD {i}")
            for i in range(6)
        ]
        resumes = [dict(cv_id=1, skills="Python"), dict(cv_id=2, skills="python!")]
        with self.assertRaisesRegex(ValueError, "Duplicate or blank resume"):
            data.prepare(
                jobs, resumes, [dict(job_id=0, cv_id=i, is_good_fit=1) for i in (1, 2)]
            )
