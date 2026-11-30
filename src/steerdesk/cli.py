"""The SteerDesk command-line interface."""
import argparse
import json
from pathlib import Path
import shlex
import sys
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
        return 0
    except (DeskError, OSError, ValueError) as exc:
        print(f"steerdesk: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
