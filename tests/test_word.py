import unittest
from io import BytesIO
from zipfile import ZipFile
from test_app import matcher, upload


def document(xml):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


class WordTests(unittest.TestCase):
    def test_word(self):
        raw = document(
            "<document><p><t>Py</t><t>thon</t></p><tbl><p><t>SQL</t></p></tbl></document>"
        )
        state = matcher.empty_state()
        matcher.add_files(
            state, "batch", [upload("bad.docx", b"bad"), upload("cv.DOCX", raw)]
        )
        self.assertEqual(state["receipt"]["added"], 1)
        self.assertEqual(matcher.text_pages(state["docs"]["batch"][0]), ["Python\nSQL"])

    def test_bad_docx(self):
        for b in [
            b"bad",
            document("<document/>"),
            document("<!DOCTYPE document><document><t>text</t></document>"),
        ]:
            with self.assertRaises(ValueError):
                matcher.read_word(b)

    def test_job_formats(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1] / "examples" / "01_JDs"
        jd = root / "ML_Job_Description.txt"
        for mode in ("batch", "single"):
            state = matcher.empty_state()
            matcher.process(
                state, mode, dict(action="job", text=jd.read_text(encoding="utf8"))
            )
            expected = state["job"]["skills"]
            self.assertEqual(len(expected), 8)
            self.assertNotIn("Salesforce", expected)
            for ext in (".docx", ".pdf"):
                f = jd.with_suffix(ext)
                matcher.process(
                    state,
                    mode,
                    dict(action="job", file=upload(f.name.upper(), f.read_bytes())),
                )
                self.assertEqual(state["job"]["skills"], expected)
                self.assertEqual(state["job"]["text"], "")
                self.assertEqual(state["job"]["kind"], ext[1:])

    def test_rejected_job_clears_previous(self):
        for name in ("old.doc", "invalid.docx", "empty.docx"):
            state = matcher.empty_state()
            matcher.process(
                state, "single", dict(action="job", text="Required skills: Python")
            )
            with self.assertRaises(ValueError):
                matcher.process(
                    state,
                    "single",
                    dict(
                        action="job",
                        file=upload(
                            name,
                            document("<document/>") if name == "empty.docx" else b"bad",
                        ),
                    ),
                )
            self.assertIsNone(state["job"])
