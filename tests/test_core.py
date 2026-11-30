import json
from pathlib import Path
import tempfile
import unittest
from steerdesk.core import DeskError, Workspace, git


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="steerdesk tests ")
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.repo = root / "research repo"
        self.repo.mkdir()
        git(self.repo, "init")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.com")
        (self.repo / "model.py").write_text("value = 1\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "Fixture")
        self.ws = Workspace(root / "workspace")
        self.ws.init(self.repo, ["sh"])

    def test_worktrees_isolate_edits_and_pin_base(self):
        a = self.ws.create("method", "Change model")
        b = self.ws.create("control", "Evaluate controls")
        (Path(a["worktree"]) / "model.py").write_text("value = 2\n")
        self.assertEqual((Path(b["worktree"]) / "model.py").read_text(), "value = 1\n")
        self.assertEqual((self.repo / "model.py").read_text(), "value = 1\n")
        self.assertEqual(a["base_commit"], b["base_commit"])
        self.assertEqual(self.ws.changes(a), ["model.py"])

    def test_review_includes_committed_and_untracked_work(self):
        t = self.ws.create("method", "Change model")
        root = Path(t["worktree"])
        (root / "model.py").write_text("value = 2\n")
        git(root, "commit", "-am", "Change")
        (root / "new.txt").write_text("new")
        text = self.ws.review("method")
        self.assertIn("+value = 2", text)
        self.assertIn("new.txt", text)

    def test_duplicate_and_bad_names_preserve_state(self):
        self.ws.create("method", "First")
        before = self.ws.path.read_text()
        for name in ["method", "../escape", "--bad", "x;touch-pwned"]:
            with self.assertRaises(DeskError):
                self.ws.create(name, "Second")
        self.assertEqual(before, self.ws.path.read_text())

    def test_invalid_base_leaves_no_task(self):
        with self.assertRaises(DeskError):
            self.ws.create("bad", "Missing base", "no-such-ref")
        self.assertEqual(self.ws.load()["tasks"], {})
        self.assertFalse((self.ws.root / "tasks" / "bad").exists())

    def test_reinit_preserves_settings(self):
        with self.assertRaises(DeskError):
            self.ws.init(self.repo, ["different"])
        self.assertEqual(self.ws.load()["agent"], ["sh"])

    def test_workspace_inside_repo_is_rejected(self):
        with self.assertRaises(DeskError):
            Workspace(self.repo / "state").init(self.repo, ["sh"])

    def test_artifact_paths_are_validated(self):
        t = self.ws.create("method", "Run")
        with self.assertRaises(DeskError):
            self.ws.record("method", result="/nonexistent/result.csv")
        result = Path(t["taskdir"]) / "outputs" / "result.txt"
        result.write_text("fixture")
        self.ws.record("method", result=result, note="Synthetic fixture")
        self.assertIn(str(result), (Path(t["taskdir"]) / "artifacts.json").read_text())
