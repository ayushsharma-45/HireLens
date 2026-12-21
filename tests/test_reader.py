"""Exercise candidate mapping and the scoped, on-demand resume reader."""

import unittest
from unittest.mock import patch

from test_app import matcher as m, make_pdf, upload
from test_studio import coverage


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.s = m.empty_state()
        self.files = [
            upload("Resume.pdf", make_pdf("Applicant A\nSkills: Word")),
            upload(
                "Resume.pdf",
                make_pdf(
                    "Applicant B\nUsed Python and SQL on a project.",
                    "More examples from B",
                ),
            ),
        ]
        m.process(self.s, "batch", dict(action="skills", values=["Python", "SQL"]))
        m.process(self.s, "batch", dict(action="files", files=self.files))
        self.ids = [doc["id"] for doc in self.s["docs"]["batch"]]
        self.rank()

    def rank(self):
        with patch.object(m, "analyze", side_effect=coverage):
            dest = m.process(self.s, "batch", dict(action="run"))
            while dest == "batch":
                dest = m.process(
                    self.s,
                    "batch",
                    dict(action="scoreMore", offset=len(self.s["task"]["rows"])),
                )
            self.assertEqual(dest, "ranking")

    def command(self, action="resume", **values):
        return m.process(self.s, "ranking", dict(action=action, **values))

    def data(self):
        return m.client_data(self.s, "ranking")

    def test_mapping_survives_sorting(self):
        a, b = self.ids
        rows = self.data()["bundle"]["rows"]
        self.assertEqual([v["id"] for v in rows], [b, a])
        self.assertEqual(
            [v["candidate"] for v in rows], ["Candidate 0002", "Candidate 0001"]
        )
        self.assertNotEqual(rows[0]["name"], rows[1]["name"])
        self.assertEqual(rows, self.data()["bundle"]["rows"])

    def test_removed_numbers_are_not_reassigned(self):
        m.process(self.s, "batch", dict(action="remove", id=self.ids[0]))
        m.process(self.s, "batch", dict(action="files", files=[self.files[0]]))
        self.rank()
        self.assertEqual(
            [v["candidate"] for v in self.data()["bundle"]["rows"]],
            ["Candidate 0002", "Candidate 0003"],
        )

    def test_pages_for_exact_candidate_and_release_on_close(self):
        a, b = self.ids
        self.command(id=b, file=self.files[1])
        view = self.data()["reader"]
        self.assertEqual((view["id"], view["number"], view["total"]), (b, 1, 2))
        self.assertIn("Applicant B", view["text"])
        self.assertNotIn("body", view)
        self.assertTrue(view["image"].startswith("iVBOR"))
        self.command("resumePage", id=b, number=2)
        self.assertEqual(self.data()["reader"]["text"], "More examples from B")
        self.command("closeResume")
        self.assertNotIn("reader", self.data())
        self.assertFalse(self.s.get("reader"))
        self.command(id=a, file=self.files[0])
        self.assertIn("Applicant A", self.data()["reader"]["text"])
        self.assertEqual(self.data()["reader"]["total"], 1)

    def test_rejects_wrong_file_or_unranked_candidate(self):
        a, b = self.ids
        with self.assertRaises(ValueError):
            self.command(id=b, file=self.files[0])
        with self.assertRaises(ValueError):
            self.command(id="unknown")
        with self.assertRaises(ValueError):
            self.command(id=a, file=self.files[1])
        with self.assertRaises(ValueError):
            m.process(self.s, "evidence", dict(action="resume", id=a))
        self.assertNotIn("reader", self.data())

    def test_page_request_cannot_switch_candidates(self):
        a, b = self.ids
        for target, idx in [(a, 1), (b, 0), (b, 3), (b, True)]:
            self.command(id=b)
            with self.assertRaises(ValueError):
                self.command("resumePage", id=target, number=idx)
            self.assertNotIn("reader", self.data())

    def test_text_view_works_without_original_and_clears_on_navigation(self):
        _, b = self.ids
        self.command(id=b)
        self.assertIsNone(self.data()["reader"]["image"])
        self.command("resumePage", id=b, number=2)
        self.assertIn("More examples", self.data()["reader"]["text"])
        self.command("go", dest="evidence", pick=b)
        self.assertNotIn("reader", m.client_data(self.s, "evidence"))
        self.assertFalse(self.s.get("reader"))

    def test_legacy_run_uses_page_text_when_fingerprint_absent(self):
        a, b = self.ids
        for doc in self.s["docs"]["batch"]:
            doc.pop("number")
            doc.pop("pdf_hash")
        self.assertEqual(m.candidate_labels(self.s)[a], "Candidate 0001")
        with self.assertRaises(ValueError):
            self.command(id=b, file=self.files[0])
        self.command(id=b, file=self.files[1])
        self.assertTrue(self.data()["reader"]["image"])
