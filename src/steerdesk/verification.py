"""Explicit checks run in a task worktree with durable output and exit status."""
import os
from pathlib import Path
import subprocess
from .core import DeskError, atomic_json, now


def verify(ws, name, command):
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise DeskError("Provide a check command after --, e.g. -- python -m unittest discover")
    task = ws.task(name)
    directory = Path(task["taskdir"])
    # Separate lock avoids interleaved verification logs without blocking task creation.
    import fcntl
    with (directory / "verification.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise DeskError("A verification is already running for this task.") from exc
        record = {"started": now(), "command": command, "log": str(directory / "verification.log")}
        atomic_json(directory / "verification.json", record)
        env = dict(os.environ, STEERDESK_OUTPUT_DIR=str(directory / "outputs"),
                   STEERDESK_PROMPT_FILE=str(directory / "prompt.md"), STEERDESK_TASK=name)
        code = 127
        with (directory / "verification.log").open("w") as log:
            try:
                process = subprocess.Popen(command, cwd=task["worktree"], env=env,
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                try:
                    for line in process.stdout:
                        print(line, end="", flush=True)
                        log.write(line)
                        log.flush()
                    code = process.wait()
                except KeyboardInterrupt:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    code = 130
                finally:
                    process.stdout.close()
            except FileNotFoundError:
                log.write(f"Executable not found: {command[0]}\n")
                print(f"Executable not found: {command[0]}")
            finally:
                record.update(finished=now(), exit_code=code)
                atomic_json(directory / "verification.json", record)
        print(f"Verification {'passed' if code == 0 else 'failed'} ({code}). Log: {record['log']}")
        return code
