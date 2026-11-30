# SteerDesk

A terminal-based agentic development environment for diffusion-steering research.
Run coding agents in separate Git worktrees, see their terminals side by side,
and review code changes and verification results before integrating them.

[Project walkthrough](https://evelynzhang5.github.io/steerdesk/) ·
[Tests](https://github.com/evelynzhang5/steerdesk/actions/workflows/tests.yml) ·
[Submission checklist](docs/SUBMISSION.md)

**Status:** first implementation. CPU fixture demo included; the fixture workers
are deterministic scripts, not AI agents. Real agents require your own installed,
authenticated CLI. The walkthrough URL works after GitHub Pages is enabled.

## Usage

### Install on your Mac

Requires Python 3.10+, Git, and tmux. With Homebrew and uv already installed:

```bash
brew install tmux
git clone https://github.com/evelynzhang5/steerdesk.git
cd steerdesk
uv sync
uv run steerdesk --help
```

If you already cloned it, run `git pull` in your checkout instead. Use `uv run`
from this directory, or install the command globally with `uv tool install .`.
SteerDesk has no Python runtime dependencies. It supports macOS/Linux, not native
Windows. Git worktrees need a repository with at least one commit.

### Try the CPU-only demo first

Run these commands from your SteerDesk checkout. Choose a destination that does
not exist; the demo refuses to overwrite an existing folder.

```bash
uv run python examples/create_demo.py "$HOME/steerdesk-demo"
uv run steerdesk -w "$HOME/steerdesk-demo/workspace" open
```

Three panes run deterministic workers which write different Python modules and
synthetic result files in isolated worktrees. This exercises the environment,
not a diffusion model. Use `Ctrl-b`, then `d` to detach; tasks keep running.

```bash
uv run steerdesk -w "$HOME/steerdesk-demo/workspace" status
uv run steerdesk -w "$HOME/steerdesk-demo/workspace" verify method -- python check.py
uv run steerdesk -w "$HOME/steerdesk-demo/workspace" verify controls -- python check.py
uv run steerdesk -w "$HOME/steerdesk-demo/workspace" verify analysis -- python check.py
uv run steerdesk -w "$HOME/steerdesk-demo/workspace" review method
uv run steerdesk -w "$HOME/steerdesk-demo/workspace" record method \
  --result "$HOME/steerdesk-demo/workspace/tasks/method/outputs/result.json" \
  --note "Synthetic fixture; no model was run"
```

New source files are initially untracked and listed separately by `review`.
Inspect them with your editor; `git add` in that worktree will include their
contents in the next diff. Never infer research success from process exit zero.

### Connect your diffusion repository

Replace the path below with your existing local clone of DSC180-Capstone. This
registers it; it does not edit or push its main branch. New task worktrees begin
at committed HEAD, so uncommitted changes in the original checkout are excluded.

```bash
uv run steerdesk -w "$HOME/steerdesk-research" init \
  /absolute/path/to/DSC180-Capstone --agent 'claude'

uv run steerdesk -w "$HOME/steerdesk-research" task create method \
  --prompt-file examples/prompts/method.md
uv run steerdesk -w "$HOME/steerdesk-research" task create controls \
  --prompt-file examples/prompts/controls.md
uv run steerdesk -w "$HOME/steerdesk-research" task create analysis \
  --prompt-file examples/prompts/analysis.md

uv run steerdesk -w "$HOME/steerdesk-research" open
```

The example uses an existing `claude` installation. SteerDesk does not install or
authenticate it. In each agent, tell it to read the prompt file printed above its
terminal. Agent commands that accept a positional prompt can be configured with
`--agent 'YOUR_AGENT {prompt}'`: the placeholder is replaced as one argv value,
without shell evaluation. Check your agent's CLI syntax. Shell operators such as
`&&` are not interpreted; use an explicit script if needed.

Use `open --shell` to inspect worktrees without an agent. `open` reattaches to
existing panes; it does not duplicate processes. `open --restart` explicitly
relaunches exited/closed tasks, preserving any still-running process. Up to three
tasks share a window; further tasks get additional windows. `Ctrl-b z` zooms a
pane, `Ctrl-b n` switches windows, and mouse selection is enabled.

### Review and verify

```bash
uv run steerdesk -w "$HOME/steerdesk-research" status --watch
uv run steerdesk -w "$HOME/steerdesk-research" task show method
uv run steerdesk -w "$HOME/steerdesk-research" review method
# Example only: choose a check that exists in your task worktree.
uv run steerdesk -w "$HOME/steerdesk-research" verify method -- \
  python -m unittest discover -s steering/steerdesk_interval
```

`verify` runs exactly the command you supply, using the task's worktree as its
working directory. Choose the correct Python environment for your research code.
The command's exit status is returned and output is saved in `verification.log`.
A new check replaces the last check's log/status. `status --json` provides machine
readable process, branch, path, last lifecycle event, and output-directory fields.

`review` compares the working tree against the original base commit: committed,
staged, and unstaged tracked edits all appear. Untracked files are listed, not
silently omitted. The diff is a net comparison, not a record of every intermediate
edit. There is no automatic commit, merge, push, or conflict resolution.

### Record research artifacts

```bash
uv run steerdesk -w "$HOME/steerdesk-research" record method \
  --config /absolute/path/to/config.json \
  --result /absolute/path/to/results.csv \
  --note 'CPU smoke test; GPU evaluation pending'
```

`record` validates existing files and records paths, timestamps and notes in
`tasks/NAME/artifacts.json`. It does not copy files or guarantee their contents
will remain unchanged. Each agent and verification process receives:

| Variable | Value |
|---|---|
| `STEERDESK_TASK` | Task name |
| `STEERDESK_PROMPT_FILE` | Absolute path to its saved task prompt |
| `STEERDESK_OUTPUT_DIR` | Dedicated folder for that task's outputs |

### What is isolated?

Git branches and working directories are separate. Worktrees share Git objects,
configuration and the host machine; they are not a security sandbox. Python
packages, ports, credentials and GPUs are not isolated. Use distinct output
folders and keep DSMLP job submission manual. Normal agent approval prompts remain
available. Prompts request CPU-only work, but do not enforce a GPU restriction.

The state directory stays outside your research repository. It contains the
workspace JSON, prompts, process records, logs, artifact references and worktrees.
There is no automatic deletion. Before manual cleanup, stop processes, review and
save changes, and use normal `git worktree remove` (without force). Keep anything
needed for your report. A workspace is tied to absolute local paths.

### Tests

```bash
uv run python -m unittest discover -s tests -v
```

The suite uses temporary repositories, including paths containing spaces, and
runs real tmux lifecycle tests when tmux is installed. GitHub Actions runs on
Python 3.10 and 3.12. See [validation notes](docs/VALIDATION.md).

## Course project

This is **Option 3: ADE**, not the CLI option. The public repository, development
history, and detailed GitHub Pages walkthrough are the submission artifacts.
See [the remaining publication and demonstration steps](docs/SUBMISSION.md).
