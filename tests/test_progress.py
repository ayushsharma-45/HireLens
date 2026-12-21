import threading
import unittest
from unittest.mock import Mock, patch
from test_app import matcher


class ProgressTests(unittest.TestCase):
    def sample(self):
        state = matcher.empty_state()
        matcher.process(state, "single", dict(action="sample"))
        return state

    def test_loading_steps_are_shared_across_observers(self):
        first = threading.Event()
        release = threading.Event()
        loader = matcher.ModelLoader()

        def load():
            loader._mark(2)
            first.set()
            if not release.wait(3):
                raise RuntimeError("test timeout")
            with loader.lock:
                loader.finished = len(matcher.STARTUP_STEPS)
                loader.models = ("one", "two", "three")

        with patch.object(loader, "_load", side_effect=load) as worker:
            self.assertEqual(loader.snapshot()["done"], 0)
            self.assertTrue(first.wait(2))
            try:
                for _ in range(4):
                    info = loader.snapshot(retry=True)
                    self.assertEqual(info["done"], 2)
                    self.assertFalse(info["ready"])
                self.assertEqual(worker.call_count, 1)
            finally:
                release.set()
            self.assertEqual(loader.get(), ("one", "two", "three"))
            self.assertTrue(loader.snapshot()["ready"])
            self.assertEqual(loader.snapshot()["done"], len(matcher.STARTUP_STEPS))
            self.assertEqual(worker.call_count, 1)

    def test_model_failure_and_explicit_retry(self):
        loader = matcher.ModelLoader()
        with patch.object(matcher, "MODEL_PATH", matcher.Path("unavailable-for-test")):
            loader.snapshot()
            loader.thread.join(timeout=3)
            first = loader.thread
            self.assertIn("coverage only", loader.snapshot()["failure"])
            self.assertIs(loader.thread, first)
            loader.snapshot(retry=True)
            self.assertIsNot(loader.thread, first)
            loader.thread.join(timeout=3)
            self.assertEqual(loader.snapshot()["done"], 0)
            self.assertFalse(loader.snapshot()["ready"])

    def test_cancel_during_startup(self):
        state = self.sample()
        snapshot = {"done": 1, "ready": False, "failure": ""}
        tracker = Mock()
        tracker.snapshot.return_value = snapshot
        with patch.object(matcher, "model_loader", return_value=tracker):
            matcher.process(state, "batch", dict(action="prepare", start=True))
            tracker.snapshot.assert_called_once_with(retry=True)
            self.assertEqual(matcher.client_data(state, "batch")["startup"], snapshot)
            matcher.process(state, "batch", dict(action="cancelRank"))
            self.assertIsNone(matcher.client_data(state, "batch")["startup"])
            self.assertIsNone(state["task"])
            self.assertFalse(state["results"])
            self.assertEqual(len(state["docs"]["batch"]), 4)

    def test_small_pool_counts_are_cumulative_and_never_inferred_from_scores(self):
        state = self.sample()
        matcher.process(
            state, "batch", dict(action="skills", values=["Python", "Docker"])
        )
        with patch.object(matcher, "hybrid_scores", side_effect=RuntimeError):
            page = matcher.process(state, "batch", dict(action="run"))
            steps = []
            while page == "batch":
                current = matcher.client_data(state, page)["progress"]
                self.assertTrue(current["coverage"])
                steps.append((current["done"], current["some"], current["all"]))
                page = matcher.process(
                    state, page, dict(action="scoreMore", offset=current["done"])
                )
        self.assertEqual(steps, [(1, 1, 1), (2, 2, 2), (3, 3, 2)])
        self.assertEqual(page, "ranking")
        self.assertEqual(
            matcher.client_data(state, page)["bundle"]["tally"],
            {"done": 4, "some": 4, "all": 3},
        )

    def test_failure_on_single_never_claims_hybrid(self):
        state = self.sample()
        state["startup"] = {"failure": "MiniLM unavailable."}
        with patch.object(matcher, "hybrid_scores") as hybrid:
            self.assertEqual(
                matcher.process(state, "single", dict(action="run")), "evidence"
            )
            hybrid.assert_not_called()
        bundle = matcher.client_data(state, "evidence")["bundle"]
        self.assertEqual(bundle["label"], "Coverage only")
        self.assertEqual(bundle["message"], "MiniLM unavailable.")

    def test_distinguishes_empty_account_from_errors(self):
        result = matcher.repo_signals("example", [], [], "browser")
        self.assertEqual(result["checked"], 0)
        self.assertEqual(result["user"], "example")
        state = self.sample()
        with patch.object(matcher, "hybrid_scores", side_effect=RuntimeError):
            matcher.process(state, "single", dict(action="run"))
        with (
            patch.object(matcher, "github_token", return_value=""),
            patch.object(
                matcher, "github_check", side_effect=ValueError("Server DNS error.")
            ),
        ):
            with self.assertRaisesRegex(
                ValueError, "Browser lookup was unavailable.*DNS"
            ):
                matcher.process(
                    state,
                    "github",
                    dict(
                        action="check", username="@demo-user", browserUnavailable=True
                    ),
                )
        data = matcher.client_data(state, "github")
        self.assertEqual(data["suggested"], "demo-user")
        self.assertIsNone(data["git"])


if __name__ == "__main__":
    unittest.main()
