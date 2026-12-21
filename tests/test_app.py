import base64
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import app as matcher


def make_pdf(*pages, locked=False):
    with pymupdf.open() as doc:
        for text in pages:
            p = doc.new_page()
            if text:
                p.insert_text((48, 48), text)
            else:
                p.draw_rect((55, 55, 100, 100))
        settings = (
            dict(
                encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="user"
            )
            if locked
            else {}
        )
        return doc.tobytes(**settings)


def upload(name, content):
    return {"name": name, "payload": base64.b64encode(content).decode("ascii")}


class Workflow(unittest.TestCase):
    def setUp(self):
        self.s = matcher.empty_state()

    def command(self, action, page="single", **payload):
        return matcher.process(self.s, page, {"action": action, **payload})

    def test_pdf_is_reduced_to_skills(self):
        pdf = make_pdf(
            "Company profile\nWe build Java apps with AWS.",
            "Requirements:\nPython, ML, fluent English\nBenefits:\nFree Excel training",
        )
        self.command("job", file=upload("role.pdf", pdf))
        self.assertEqual(
            self.s["job"]["skills"], ["Python", "Machine learning", "Fluent English"]
        )
        self.assertEqual(self.s["job"]["text"], "")
        self.assertNotIn("Java", json.dumps(matcher.client_data(self.s, "single")))

    def test_short_skills_languages_and_punctuation(self):
        text = "Skills: SQL, ML, C++, C#, .NET, Python, Python, Go, CI/CD, fluent in English and Hindi"
        names, _ = matcher.extract_job(text)
        self.assertEqual(
            set(names),
            {
                "SQL",
                "Machine learning",
                "C++",
                "C#",
                ".NET",
                "Python",
                "Go",
                "CI/CD",
                "Fluent English",
                "Fluent Hindi",
            },
        )
        self.assertEqual(len(names), len(set(names)))

    def test_soft_skills_and_unknown_terms(self):
        s, u = matcher.extract_job(
            "Required skills: Communication skills, negotiation, Wireframing, time management, patient care"
        )
        self.assertEqual(
            s, ["Communication", "Negotiation", "Time management", "Patient care"]
        )
        self.assertIn("Wireframing", u)

    def test_custom_skills(self):
        self.command("skills", values=["  ML ", "machine learning", "Quantum optics"])
        self.assertEqual(
            self.s["job"]["skills"], ["Machine learning", "Quantum optics"]
        )
        self.assertEqual(
            matcher.evidence(["Studied quantum optics."], ["Quantum optics"])[0][
                "level"
            ],
            1,
        )

    def test_invalid_replacement_clears_old_matches(self):
        for data in [b"invalid", b"", make_pdf(""), make_pdf("SQL", locked=True)]:
            self.command("job", text="Skills: Docker")
            self.s["results"] = {"single": {}}
            with self.assertRaises(ValueError):
                self.command("job", file=upload("bad.pdf", data))
            self.assertIsNone(self.s["job"])
            self.assertFalse(self.s["results"])

    def test_partial_scan(self):
        pages, warning = matcher.pdf_pages(
            make_pdf("Python", "", "ML"), "job description"
        )
        self.assertIn("2", warning)
        self.assertEqual(len(pages), 3)

    def test_project_evidence_beats_a_list(self):
        evidence = matcher.evidence(
            [
                "Skills: Python and Git.",
                "Built a Python data pipeline for 40 clients.\nEnglish",
            ],
            ["Python", "Git", "Fluent English"],
        )
        self.assertEqual([e["level"] for e in evidence], [3, 1, 0])
        self.assertEqual(evidence[0]["page"], 2)

    def test_accepted_skills_only_reach_scoring(self):
        self.command("job", text="We provide AWS services. Skills: Python, Go")
        self.command("skills", values=["Python", "LabVIEW"])
        self.command("files", files=[upload("r.pdf", make_pdf("Python, SQL"))])
        with patch.object(matcher, "hybrid_scores") as score:

            def fake(rows, texts, skills):
                rows[0]["score"] = 0.5
                self.assertEqual(skills, ["Python", "LabVIEW"])

            score.side_effect = fake
            self.assertEqual(self.command("run"), "evidence")
            score.assert_called_once()
        self.command("skills", values=["SQL"])
        self.assertFalse(self.s["results"])

    def test_batch_skips_bad_and_duplicate_files(self):
        data = make_pdf("SQL")
        self.command(
            "files",
            page="batch",
            files=[
                upload("A.pdf", data),
                upload("B.pdf", make_pdf("SQL")),
                upload("C.pdf", b"?"),
            ],
        )
        self.assertEqual(len(self.s["docs"]["batch"]), 1)
        self.assertIn("Duplicate", self.s["error"])
        self.assertFalse(self.s["docs"]["single"])

    def test_fallback_and_interview(self):
        with patch.object(matcher, "MODEL_PATH", Path("unavailable")):
            rows, label, message = matcher.analyze(
                [dict(id="one", name="A", pages=["Python"])], ["SQL", "Python"]
            )
        self.assertEqual(label, "Coverage only")
        self.assertTrue(message)
        self.assertEqual(rows[0]["score"], 0.5)
        prompts = matcher.interview(["SQL", "Python"], rows[0])
        self.assertIn("join", prompts[0]["follow"])
        self.assertEqual(prompts[1]["quote"], "Python")

    def test_public_profile_request(self):
        self.assertEqual(
            matcher.profile_suggestion(
                ["Portfolio: https://github.com/Test-User/project"]
            ),
            "test-user",
        )
        self.assertEqual(matcher.profile_suggestion(["github.com/a github.com/b"]), "")

        def stub(req, timeout):
            self.assertEqual(
                req.full_url,
                "https://api.github.com/users/test-user/repos?type=owner&sort=pushed&per_page=100",
            )
            self.assertIsNone(req.data)
            data = [
                {"name": "A", "language": "Python", "topics": ["machine-learning"]},
                {"name": "B", "fork": True, "language": "SQL"},
            ]
            return io.BytesIO(json.dumps(data).encode())

        result = matcher.github_check(
            "https://github.com/test-user",
            ["SQL", "Machine learning", "Python"],
            opener=stub,
        )
        self.assertEqual(len(result["repos"]), 1)
        self.assertEqual(
            [h["skill"] for h in result["repos"][0]["hits"]],
            ["Python", "Machine learning"],
        )
        with self.assertRaises(ValueError):
            matcher.github_check("https://example.org/name", [], opener=stub)

    def test_reset(self):
        self.command("sample")
        self.assertEqual(len(self.s["docs"]["batch"]), 4)
        self.command("reset")
        self.assertIsNone(self.s["job"])
        self.assertFalse(any(self.s["docs"].values()))


if __name__ == "__main__":
    unittest.main()
