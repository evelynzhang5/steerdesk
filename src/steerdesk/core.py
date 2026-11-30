"""Workspace persistence and Git operations. macOS/Linux only."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


class DeskError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run(argv, cwd=None, check=True):
    try:
        result = subprocess.run([str(x) for x in argv], cwd=cwd, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError as exc:
        raise DeskError(f"Command not found: {argv[0]}") from exc
    if check and result.returncode:
        raise DeskError(result.stderr.strip() or result.stdout.strip() or f"Command failed: {argv[0]}")
    return result


def git(repo, *args):
    return run(["git", "-C", repo, *args]).stdout.strip()


def atomic_json(path, data):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(data, out, indent=2)
            out.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


class Workspace:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.path = self.root / "workspace.json"

    @contextmanager
    def locked(self):
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def load(self):
        if not self.path.exists():
            raise DeskError(f"Workspace not initialized: {self.root}. Run init first.")
        try:
            return json.loads(self.path.read_text())
        except (ValueError, OSError) as exc:
            raise DeskError(f"Cannot read workspace state: {exc}") from exc

    def save(self, data):
        atomic_json(self.path, data)

    def init(self, repo, agent):
        repo = Path(repo).expanduser().resolve()
        repo = Path(git(repo, "rev-parse", "--show-toplevel"))
        if self.root == repo or repo in self.root.parents:
            raise DeskError("Put the workspace outside the research repository.")
        git(repo, "rev-parse", "HEAD")
        if not agent:
            raise DeskError("Agent command must not be empty.")
        with self.locked():
            if self.path.exists():
                raise DeskError("Workspace already initialized; existing settings were preserved.")
            self.save({"version": 1, "repo": str(repo), "agent": agent, "tasks": {},
                       "session": "steerdesk-" + hashlib.sha256(str(self.root).encode()).hexdigest()[:10]})
        return repo

    def task(self, name):
        tasks = self.load()["tasks"]
        if name not in tasks:
            raise DeskError(f"Unknown task: {name}")
        return tasks[name]

    def create(self, name, prompt, base="HEAD"):
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", name):
            raise DeskError("Task names must start with a lowercase letter and contain up to 40 letters, digits or hyphens.")
        if not prompt.strip():
            raise DeskError("A non-empty task prompt is required.")
        with self.locked():
            data = self.load()
            if name in data["tasks"]:
                raise DeskError(f"Task already exists: {name}")
            repo = data["repo"]
            sha = git(repo, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}")
            branch = f"{data['session']}/{name}"
            worktree = self.root / "worktrees" / name
            taskdir = self.root / "tasks" / name
            if worktree.exists() or taskdir.exists():
                raise DeskError("Task paths already exist; no files were changed.")
            worktree.parent.mkdir(exist_ok=True)
            git(repo, "worktree", "add", "-b", branch, str(worktree), sha)
            try:
                taskdir.mkdir(parents=True)
                (taskdir / "outputs").mkdir()
                (taskdir / "prompt.md").write_text(prompt + "\n")
                task = {"name": name, "prompt": prompt, "branch": branch,
                        "worktree": str(worktree), "base_commit": sha,
                        "created": now(), "taskdir": str(taskdir)}
                data["tasks"][name] = task
                self.save(data)
            except Exception:
                # Never force-remove a worktree: preserve unexpected edits.
                run(["git", "-C", repo, "worktree", "remove", str(worktree)], check=False)
                raise
        return task

    def changes(self, task):
        repo, base = task["worktree"], task["base_commit"]
        tracked = git(repo, "diff", "--name-only", base, "--").splitlines()
        untracked = git(repo, "ls-files", "--others", "--exclude-standard").splitlines()
        return sorted(set(tracked + untracked))

    def review(self, name):
        task = self.task(name)
        repo, base = task["worktree"], task["base_commit"]
        diff = git(repo, "diff", "--no-ext-diff", "--no-textconv", base, "--")
        untracked = git(repo, "ls-files", "--others", "--exclude-standard")
        return f"Task: {name}\nBase: {base}\nBranch: {task['branch']}\n\n{diff or '(no tracked changes)'}\n\nUntracked files (contents not in diff):\n{untracked or '(none)'}"

    def record(self, name, config=None, result=None, note=None):
        task = self.task(name)
        with self.locked():
            path = Path(task["taskdir"]) / "artifacts.json"
            records = json.loads(path.read_text()) if path.exists() else []
            item = {"time": now(), "note": note}
            for key, value in [("config", config), ("result", result)]:
                if value:
                    candidate = Path(value).expanduser().resolve()
                    if not candidate.is_file():
                        raise DeskError(f"Artifact does not exist: {candidate}")
                    item[key] = str(candidate)
            if not (config or result or note):
                raise DeskError("Provide --config, --result or --note.")
            records.append(item)
            atomic_json(path, records)
        return item
