"""Deterministic demo worker, NOT an AI agent or a diffusion experiment."""
import json
import os
from pathlib import Path
import time

name = os.environ["STEERDESK_TASK"]
out = Path(os.environ["STEERDESK_OUTPUT_DIR"])
print("SYNTHETIC DEMO WORKER — no model / no API / no GPU", flush=True)
print("Task:", name, "\nWorking directory:", Path.cwd(), flush=True)
print("Reading task prompt...", flush=True)
time.sleep(.2)
print(Path(os.environ["STEERDESK_PROMPT_FILE"]).read_text(), flush=True)
if name == "method":
    Path("interval.py").write_text('def validate(start, end):\n    if not 0 <= start < end <= 1:\n        raise ValueError("Expected 0 <= start < end <= 1")\n    return start, end\n')
    artifact = {"fixture": True, "task": name, "start": .2, "end": .7}
elif name == "controls":
    Path("audit.py").write_text('def missing_controls(methods):\n    return sorted({"unsteered", "random", "learned"} - set(methods))\n')
    artifact = {"fixture": True, "task": name, "missing": ["random"]}
else:
    Path("summary.py").write_text('def mean(values):\n    if not values:\n        raise ValueError("No observations")\n    return sum(values) / len(values)\n')
    artifact = {"fixture": True, "task": name, "illustrative_mean": .5}
(out / "result.json").write_text(json.dumps(artifact, indent=2) + "\n")
print("Created task-specific Python module and outputs/result.json", flush=True)
print("No research claim: all outputs are synthetic fixtures.", flush=True)
