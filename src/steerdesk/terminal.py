"""tmux integration. Opening an existing pane never starts a second agent."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from .core import DeskError, atomic_json, run


def tmux(*args, check=True):
    return run(["tmux", *args], check=check)


def panes(session):
    if not shutil.which("tmux"):
        return {}
    result = tmux("list-panes", "-s", "-t", "=" + session, "-F", "#{pane_id}|#{pane_dead}|#{pane_dead_status}", check=False)
    if result.returncode:
        return {}
    return {parts[0]: parts[1:] for line in result.stdout.splitlines() if (parts := line.split("|"))}


def read_record(task, filename):
    path = Path(task["taskdir"]) / filename
    return json.loads(path.read_text()) if path.exists() else {}


def status_rows(ws):
    data = ws.load()
    live = panes(data["session"])
    rows = []
    for task in data["tasks"].values():
        record = read_record(task, "run.json")
        pane = live.get(task.get("pane"))
        if pane and pane[0] == "0":
            state = "running"
        elif record.get("finished"):
            state = f"exited ({record['exit_code']})"
        elif record or task.get("pane"):
            state = "interrupted/closed"
        else:
            state = "not started"
        check = read_record(task, "verification.json")
        outcome = ("passed" if check["exit_code"] == 0 else f"failed ({check['exit_code']})") if "exit_code" in check else "not run"
        try:
            changed = str(len(ws.changes(task)))
        except DeskError:
            changed = "unavailable"
        rows.append({"task": task["name"], "process": state, "files": changed,
                     "check": outcome, "branch": task["branch"], "worktree": task["worktree"],
                     "last_event": record.get("finished", record.get("started", task["created"])),
                     "outputs": str(Path(task["taskdir"]) / "outputs")})
    return rows


def format_status(ws):
    rows = status_rows(ws)
    lines = ["STEERDESK / research workspace", str(ws.root), "",
             f"{'TASK':24} {'PROCESS':22} {'FILES':6} CHECK", "-" * 78]
    for r in rows:
        lines.append(f"{r['task']:24} {r['process']:22} {r['files']:6} {r['check']}")
        lines.append(f"  branch: {r['branch']}")
        lines.append(f"  path:   {r['worktree']}")
    if not rows:
        lines.append("No tasks yet. Use task create NAME --prompt '...'.")
    lines.extend(["", "Process exit is not research success. Review diffs and verification results."])
    return "\n".join(lines)


def open_workspace(ws, shell=False, detach=False, restart=False):
    if not shutil.which("tmux"):
        raise DeskError("tmux is required for open. On macOS: brew install tmux")
    with ws.locked():
        data = ws.load()
        if not data["tasks"]:
            raise DeskError("Create at least one task before opening the workspace.")
        agent = [os.environ.get("SHELL", "/bin/bash")] if shell else data["agent"]
        if not shutil.which(agent[0]):
            raise DeskError(f"Agent executable not found: {agent[0]}. Install it or use open --shell.")
        session = data["session"]
        existing = panes(session)
        for index, task in enumerate(data["tasks"].values()):
            old = existing.get(task.get("pane"))
            if old and (old[0] == "0" or not restart):
                continue
            if not old and read_record(task, "run.json") and not restart:
                continue
            env = ["env", f"PYTHONPATH={Path(__file__).resolve().parent.parent}"]
            argv = env + [sys.executable, "-m", "steerdesk.runner", str(ws.root), task["name"]]
            if shell:
                argv.append("--shell")
            command = shlex.join(argv)
            if old:
                pane = task["pane"]
            elif tmux("has-session", "-t", "=" + session, check=False).returncode:
                pane = tmux("new-session", "-d", "-s", session, "-n", "tasks-1", "-x", "180", "-y", "45",
                            "-P", "-F", "#{pane_id}", "-c", task["worktree"], "/bin/sh").stdout.strip()
                tmux("set-option", "-t", "=" + session, "mouse", "on")
                tmux("set-option", "-t", "=" + session, "status-style", "bg=#142332,fg=#a7c5d9")
                tmux("set-option", "-t", "=" + session, "status-left-length", "40")
                tmux("set-option", "-t", "=" + session, "status-left", " STEERDESK | ")
                tmux("set-option", "-t", "=" + session, "status-right", " Ctrl-b d: detach | Ctrl-b z: zoom ")
            elif index % 3 == 0:
                pane = tmux("new-window", "-d", "-t", session + ":", "-n", f"tasks-{index // 3 + 1}",
                            "-P", "-F", "#{pane_id}", "-c", task["worktree"], "/bin/sh").stdout.strip()
            else:
                target = next(reversed(panes(session)))
                pane = tmux("split-window", "-d", "-t", target, "-P", "-F", "#{pane_id}",
                            "-c", task["worktree"], "/bin/sh").stdout.strip()
            tmux("set-option", "-w", "-t", pane, "remain-on-exit", "on")
            tmux("set-option", "-w", "-t", pane, "pane-border-status", "top")
            tmux("set-option", "-w", "-t", pane, "pane-border-format", " #{pane_index} | #{pane_title} ")
            tmux("select-pane", "-t", pane, "-T", task["name"])
            task["pane"] = pane
            ws.save(data)
            tmux("respawn-pane", "-k", "-t", pane, "-c", task["worktree"], command)
            tmux("select-layout", "-t", pane, "even-horizontal")
        if not panes(session):
            raise DeskError("Previous tasks have ended. Use open --restart to explicitly relaunch them.")
    if detach:
        print(f"Workspace ready. Attach: tmux attach -t {session}")
    else:
        action = "switch-client" if os.environ.get("TMUX") else "attach-session"
        subprocess.run(["tmux", action, "-t", session], check=True)
