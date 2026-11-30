"""Run an interactive agent on its real terminal; store factual lifecycle events."""
import json
import os
from pathlib import Path
import subprocess
import sys
from .core import Workspace, atomic_json, now


def main():
    ws = Workspace(sys.argv[1])
    task = ws.task(sys.argv[2])
    taskdir = Path(task["taskdir"])
    shell = "--shell" in sys.argv[3:]
    command = [os.environ.get("SHELL", "/bin/bash")] if shell else ws.load()["agent"]
    command = [part.replace("{prompt}", task["prompt"]) for part in command]
    env = dict(os.environ, STEERDESK_TASK=task["name"],
               STEERDESK_PROMPT_FILE=str(taskdir / "prompt.md"),
               STEERDESK_OUTPUT_DIR=str(taskdir / "outputs"))
    record = {"started": now(), "command": command, "mode": "shell" if shell else "agent"}
    atomic_json(taskdir / "run.json", record)
    print(f"\033[1;36mSTEERDESK / {task['name']}\033[0m", flush=True)
    print(f"Branch: {task['branch']}\nBase: {task['base_commit'][:12]}", flush=True)
    print(f"\nTASK\n{task['prompt']}\n\nOutputs: {taskdir / 'outputs'}", flush=True)
    print("\nThe task is in $STEERDESK_PROMPT_FILE. Use it as your agent's instructions.", flush=True)
    print("Normal agent permissions apply. GPU submission remains manual.\n", flush=True)
    code = 127
    try:
        code = subprocess.call(command, cwd=task["worktree"], env=env)
    except FileNotFoundError:
        print(f"Executable not found: {command[0]}", flush=True)
    except KeyboardInterrupt:
        code = 130
    finally:
        record.update(finished=now(), exit_code=code)
        atomic_json(taskdir / "run.json", record)
    print(f"\nProcess exited ({code}). Review and verify before integrating.", flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
