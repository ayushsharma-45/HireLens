import io
import json
import socket
import ssl
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from test_app import make_pdf, matcher, upload


class BulkTests(unittest.TestCase):
    def setUp(self):
        self.state = matcher.empty_state()
        self.command("skills", values=["Python", "SQL"])

    def command(self, action, **body):
        return matcher.process(self.state, "batch", dict(action=action, **body))

    def add(self, count):
        for start in range(0, count, 17):
            self.command(
                "files",
                files=[
                    upload(
                        f"cv-{i}.pdf",
                        make_pdf(f"Candidate {i}\nPython" + (" SQL" if i % 2 else "")),
                    )
                    for i in range(start, min(start + 17, count))
                ],
            )

    def test_one_ranking_larger_than_one_scoring_block(self):
        self.add(75)
        self.assertEqual(len(self.state["docs"]["batch"]), 75)
        self.command(
            "files",
            files=[
                upload("again.pdf", make_pdf("Candidate 0\nPython")),
                upload("invalid.pdf", b""),
            ],
        )
        self.assertEqual(len(self.state["receipt"]["skipped"]), 2)
        self.assertEqual(self.state["receipt"]["added"], 0)
        data = matcher.client_data(self.state, "batch")
        self.assertEqual(data["docCount"], 75)
        self.assertLessEqual(len(data["docs"]), matcher.DOC_PAGE)
        self.assertNotIn("packed", json.dumps(data))

        def fake(rows, texts, skills):
            for row in rows:
                index = int(row["name"].split("-")[1].split(".")[0])
                row.update(score=index / 100, semantic=0.9, xgb=0.5, keyword=0.4)

        with patch.object(matcher, "hybrid_scores", side_effect=fake) as mock:
            page = self.command("run")
            self.assertEqual(page, "batch")
            self.command("scoreMore", offset=0)
            self.assertEqual(len(self.state["task"]["rows"]), matcher.SCORE_BLOCK)
            while page == "batch":
                page = self.command("scoreMore", offset=len(self.state["task"]["rows"]))
            self.assertEqual(mock.call_count, 3)
        self.assertEqual(page, "ranking")
        rows = matcher.client_data(self.state, page)["bundle"]["rows"]
        self.assertEqual(
            [r["name"] for r in rows], [f"cv-{i}.pdf" for i in reversed(range(75))]
        )
        self.assertTrue(
            all("evidence" not in r and len(r["levels"]) == 2 for r in rows)
        )
        self.command("select", id=rows[51]["id"])
        expanded = matcher.client_data(self.state, "evidence")["bundle"]["rows"]
        self.assertEqual(
            [r["name"] for r in expanded if "evidence" in r], ["cv-23.pdf"]
        )
        self.assertEqual(len(expanded[51]["evidence"]), 2)
        self.command("remove", id=rows[51]["id"])
        self.assertFalse(self.state["results"])
        self.command(
            "files", files=[upload("cv-23.pdf", make_pdf("Candidate 23\nPython SQL"))]
        )
        self.assertEqual(self.state["receipt"]["added"], 1)
        self.assertEqual(self.state["docs"]["batch"][-1]["name"], "cv-23.pdf")

    def test_interrupted_scoring_no_partial_result(self):
        self.add(45)
        with patch.object(matcher, "hybrid_scores", side_effect=RuntimeError()):
            self.command("run")
            self.command("cancelRank")
            self.assertIsNone(self.state["task"])
            self.assertFalse(self.state["results"])
            self.assertEqual(len(self.state["docs"]["batch"]), 45)
            self.command("run")
            self.assertEqual(
                self.command("scoreMore", offset=matcher.SCORE_BLOCK), "ranking"
            )

    def test_late_model_error_uses_same_formula_for_all(self):
        self.add(72)

        def fail_later(rows, texts, skills):
            if rows[0]["name"] != "cv-0.pdf":
                raise RuntimeError
            for r in rows:
                r.update(score=0.1, semantic=0.1, xgb=0.1, keyword=0.1)

        with patch.object(matcher, "hybrid_scores", side_effect=fail_later) as mocked:
            self.command("run")
            self.command("scoreMore", offset=matcher.SCORE_BLOCK)
            self.command("scoreMore", offset=2 * matcher.SCORE_BLOCK)
            self.assertEqual(mocked.call_count, 2)
        bundle = self.state["results"]["batch"]
        self.assertEqual(bundle["label"], "Coverage only")
        self.assertTrue(
            all(
                row["score"] == row["coverage"] and "semantic" not in row
                for row in bundle["rows"]
            )
        )
        self.assertEqual(
            [r["name"] for r in bundle["rows"][:36]],
            [f"cv-{i}.pdf" for i in range(1, 72, 2)],
        )


class GitHubTests(unittest.TestCase):
    def test_profile_input_and_response_filter(self):
        for raw in (
            "@demo-user",
            "github.com/demo-user/",
            "https://github.com/demo-user?tab=repositories",
        ):
            self.assertEqual(matcher.github_handle(raw), "demo-user")
        for raw in (
            "https://example.org/anyone",
            "https://github.com/demo/repo",
            "foo--bar",
            "",
        ):
            with self.assertRaises(ValueError):
                matcher.github_handle(raw)
        repos = [
            {"name": "A", "owner": {"login": "demo-user"}, "language": "Python"},
            {"name": "B", "fork": True},
            {"name": "C", "private": True},
            {"name": "D", "owner": {"login": "other-user"}},
        ]
        result = matcher.repo_signals("demo-user", ["Python"], repos, "browser")
        self.assertEqual([r["name"] for r in result["repos"]], ["A"])
        self.assertEqual(result["source"], "browser")

    def test_server_request_and_retry(self):
        opener = Mock(side_effect=[TimeoutError(), io.BytesIO(b"[]")])
        with patch.object(matcher.time, "sleep"):
            result = matcher.github_check(
                "test", ["Python"], opener=opener, token="test_only"
            )
        self.assertEqual(opener.call_count, 2)
        req = opener.call_args.args[0]
        self.assertEqual(req.get_header("Authorization"), "Bearer test_only")
        self.assertIsNone(req.data)
        self.assertNotIn("test_only", json.dumps(result))
        self.assertNotIn("Python", req.full_url)

    def test_error_messages(self):
        for error, message, attempts in [
            (URLError(ssl.SSLError()), "TLS", 1),
            (URLError(socket.gaierror()), "DNS", 2),
            (TimeoutError(), "timed out", 2),
            (HTTPError("", 404, "", {}, None), "not found", 1),
            (HTTPError("", 401, "", {}, None), "token", 1),
            (HTTPError("", 403, "", {"X-RateLimit-Remaining": "0"}, None), "quota", 1),
            (HTTPError("", 429, "", {"Retry-After": "55"}, None), "55 seconds", 1),
        ]:
            with self.subTest(message=message), patch.object(matcher.time, "sleep"):
                opener = Mock(side_effect=error)
                with self.assertRaisesRegex(ValueError, message):
                    matcher.github_check("test", [], opener=opener)
                self.assertEqual(opener.call_count, attempts)
        with self.assertRaisesRegex(ValueError, "unexpected response"):
            matcher.github_check(
                "test", [], opener=Mock(return_value=io.BytesIO(b"<html>"))
            )

    def test_lookup_failure_keeps_username_and_success_is_cached(self):
        s = matcher.empty_state()
        matcher.process(s, "single", {"action": "sample"})
        with patch.object(matcher, "hybrid_scores", side_effect=RuntimeError):
            page = matcher.process(s, "batch", {"action": "run"})
            while page == "batch":
                page = matcher.process(
                    s, page, dict(action="scoreMore", offset=len(s["task"]["rows"]))
                )
        cmd = {"action": "check", "username": "@demo-user"}
        with (
            patch.object(matcher, "github_token", return_value=""),
            patch.object(
                matcher,
                "github_check",
                side_effect=[
                    ValueError("timeout"),
                    {"user": "demo-user", "repos": [], "source": "server"},
                ],
            ) as mock,
        ):
            with self.assertRaises(ValueError):
                matcher.process(s, "github", cmd)
            self.assertEqual(matcher.client_data(s, "github")["suggested"], "demo-user")
            matcher.process(s, "github", cmd)
            matcher.process(s, "github", cmd)
            self.assertEqual(mock.call_count, 2)
        matcher.process(s, "github", dict(cmd, action="browserCheck", repos=[]))
        self.assertEqual(matcher.client_data(s, "github")["git"]["source"], "browser")
        matcher.process(s, "github", {"action": "reset"})
        self.assertEqual(s["gh_cache"], {})
        self.assertEqual(s["handles"], {})


if __name__ == "__main__":
    unittest.main()
