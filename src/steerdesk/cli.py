"""The SteerDesk command-line interface."""
import argparse
import json
from pathlib import Path
import shlex
import sys
import time
from .core import DeskError, Workspace

DEFAULT = Path.home() / ".local" / "share" / "steerdesk" / "default"


def parser():
    p = argparse.ArgumentParser(description="SteerDesk — parallel research coding workspaces")
    p.add_argument("-w", "--workspace", default=str(DEFAULT), help="State directory, outside your research repo")
    sub = p.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init", help="Register a research Git repository")
    init.add_argument("repo")
    init.add_argument("--agent", default="claude", help="Agent command, parsed as argv; optional {prompt} placeholder")
    task = sub.add_parser("task", help="Manage task worktrees").add_subparsers(dest="task_action", required=True)
    create = task.add_parser("create")
    create.add_argument("name")
    prompts = create.add_mutually_exclusive_group(required=True)
    prompts.add_argument("--prompt")
    prompts.add_argument("--prompt-file")
    create.add_argument("--base", default="HEAD")
    show = task.add_parser("show")
    show.add_argument("name")
    review = sub.add_parser("review", help="Diff against the task's recorded base, including committed edits")
    review.add_argument("name")
    record = sub.add_parser("record", help="Associate config/results with a research task")
    record.add_argument("name")
    record.add_argument("--config")
    record.add_argument("--result")
    record.add_argument("--note")
    status = sub.add_parser("status", help="Show process, file and verification status")
    status.add_argument("--json", action="store_true")
    status.add_argument("--watch", action="store_true", help="Refresh every two seconds")
    launch = sub.add_parser("open", help="Open side-by-side interactive tmux panes")
    launch.add_argument("--shell", action="store_true", help="Use shells instead of an agent")
    launch.add_argument("--detach", action="store_true")
    launch.add_argument("--restart", action="store_true", help="Explicitly relaunch ended tasks; running agents are preserved")
    check = sub.add_parser("verify", help="Run an explicit check in a task worktree")
    check.add_argument("name")
    check.add_argument("command", nargs=argparse.REMAINDER)
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    ws = Workspace(args.workspace)
    try:
        if args.action == "init":
            repo = ws.init(args.repo, shlex.split(args.agent))
            print(f"Registered {repo}\nWorkspace: {ws.root}")
        elif args.action == "task":
            if args.task_action == "create":
                prompt = Path(args.prompt_file).read_text() if args.prompt_file else args.prompt
                print(json.dumps(ws.create(args.name, prompt, args.base), indent=2))
            else:
                print(json.dumps(ws.task(args.name), indent=2))
        elif args.action == "review":
            print(ws.review(args.name))
        elif args.action == "record":
            print(json.dumps(ws.record(args.name, args.config, args.result, args.note), indent=2))
        elif args.action == "open":
            from .terminal import open_workspace
            open_workspace(ws, args.shell, args.detach, args.restart)
        elif args.action == "status":
            from .terminal import format_status, status_rows
            while True:
                if args.watch and sys.stdout.isatty():
                    print("\033[2J\033[H", end="")
                print(json.dumps(status_rows(ws), indent=2) if args.json else format_status(ws), flush=True)
                if not args.watch:
                    break
                time.sleep(2)
        elif args.action == "verify":
            from .verification import verify
            return verify(ws, args.name, args.command)
        return 0
    except KeyboardInterrupt:
        return 130
    except (DeskError, OSError, ValueError) as exc:
        print(f"steerdesk: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
