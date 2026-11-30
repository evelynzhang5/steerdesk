import json
from pathlib import Path
import shutil
import sys
import time
import unittest
import test_core
from steerdesk.core import run
from steerdesk.terminal import open_workspace, panes, status_rows
from steerdesk.verification import verify


class ExecutionTests(unittest.TestCase):
    setUp = test_core.WorkspaceTests.setUp

    def test_verify_success_failure_and_missing_executable(self):
        t = self.ws.create("check", "Check outputs")
        self.assertEqual(verify(self.ws, "check", [sys.executable, "-c", "import os; print(os.getcwd()); print(os.environ['STEERDESK_TASK'])"]), 0)
        log = (Path(t["taskdir"]) / "verification.log").read_text()
        self.assertIn(t["worktree"], log)
        self.assertIn("check", log)
        self.assertEqual(verify(self.ws, "check", [sys.executable, "-c", "raise SystemExit(3)"]), 3)
        self.assertEqual(status_rows(self.ws)[0]["check"], "failed (3)")
        self.assertEqual(verify(self.ws, "check", ["steerdesk-no-such-command"]), 127)

    @unittest.skipUnless(shutil.which("tmux"), "tmux not installed")
    def test_tmux_lifecycle_reopen_and_explicit_restart(self):
        d = self.ws.load()
        d["agent"] = [sys.executable, "-c", "from pathlib import Path; p=Path('counter'); p.write_text(str(int(p.read_text())+1) if p.exists() else '1'); print('fixture completed')"]
        self.ws.save(d)
        self.addCleanup(lambda: run(["tmux", "kill-session", "-t", "=" + d["session"]], check=False))
        for name in ["method", "controls", "analysis", "fourth"]:
            self.ws.create(name, "Fixture task")
        open_workspace(self.ws, detach=True)
        self.wait_finished(4)
        before = set(panes(d["session"]))
        self.assertEqual(len(before), 4)
        open_workspace(self.ws, detach=True)
        self.assertEqual(before, set(panes(d["session"])))
        for t in self.ws.load()["tasks"].values():
            self.assertEqual((Path(t["worktree"]) / "counter").read_text(), "1")
        open_workspace(self.ws, detach=True, restart=True)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if all((Path(t["worktree"]) / "counter").read_text() == "2" for t in self.ws.load()["tasks"].values()):
                break
            time.sleep(.05)
        self.assertTrue(all((Path(t["worktree"]) / "counter").read_text() == "2" for t in self.ws.load()["tasks"].values()))

    def wait_finished(self, n):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if sum(row["process"] == "exited (0)" for row in status_rows(self.ws)) == n:
                return
            time.sleep(.05)
        self.fail(str(status_rows(self.ws)))
