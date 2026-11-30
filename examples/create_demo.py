"""Create an isolated demo repository. Refuses to overwrite an existing folder."""
import argparse
from pathlib import Path
import shlex
import sys
from steerdesk.core import Workspace, git

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("destination", help="New directory outside the SteerDesk checkout")
args = p.parse_args()
root = Path(args.destination).expanduser().resolve()
root.mkdir(parents=True, exist_ok=False)
repo = root / "research"
repo.mkdir()
git(repo, "init")
git(repo, "config", "user.name", "SteerDesk Demo")
git(repo, "config", "user.email", "demo@example.invalid")
(repo / "README.md").write_text("# Synthetic diffusion workflow fixture\nNo model is run; these are deterministic software checks.\n")
(repo / "check.py").write_text('''import os
from pathlib import Path
role = os.environ["STEERDESK_TASK"]
if role == "method":
    from interval import validate
    assert validate(.2, .7) == (.2, .7)
    try:
        validate(.8, .2)
    except ValueError:
        pass
    else:
        raise AssertionError("Reversed interval accepted")
elif role == "controls":
    from audit import missing_controls
    assert missing_controls(["unsteered", "learned"]) == ["random"]
else:
    from summary import mean
    assert mean([.2, .8]) == .5
assert (Path(os.environ["STEERDESK_OUTPUT_DIR"]) / "result.json").exists()
print("PASS: synthetic fixture checks for", role)
''')
git(repo, "add", ".")
git(repo, "commit", "-m", "Add synthetic research fixture")
ws = Workspace(root / "workspace")
worker = Path(__file__).with_name("demo_worker.py").resolve()
ws.init(repo, [sys.executable, str(worker)])
for name, prompt in [("method", "Create interval validation with invalid-input handling."),
                     ("controls", "Report missing control groups in fixture data."),
                     ("analysis", "Summarize explicitly synthetic fixture values.")]:
    ws.create(name, prompt)
print("Demo ready. These workers are deterministic scripts, not AI agents.")
print("Run:", shlex.join(["steerdesk", "-w", str(ws.root), "open"]))
