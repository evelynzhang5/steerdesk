# Two real agents side by side

Run from your SteerDesk checkout on your Mac. Your Claude CLI must already work.
These tasks are independent, CPU-only helpers. They do not depend on the previous
interval validator or each other. The two calls may consume agent credits.

## Recorded two-agent session — December 5, 2026

Evelyn opened two Claude Code sessions side by side in one SteerDesk tmux window.
The seed-audit agent worked on seed/control auditing; the metric-summary agent
worked on metric aggregation. Each used a separate Git worktree and branch.
Both agents subsequently displayed completion handoffs.

### 1. Two agent terminals open

![Two Claude Code panes in different worktrees](screenshots/parallel-agents-open.webp)

At 10:56 AM, the left pane identifies seed-audit and the right pane identifies
metric-summary. Both are open at their prompts. This captures the side-by-side
environment, not active editing by itself.

### 2. Both agents report completion

![Both agents display completion handoffs](screenshots/parallel-agents-completed.webp)

The 10:58 AM capture shows both completion messages, each displaying 10:57 AM.
They report task-specific implementation decisions and separate handoff paths.
Displayed durations are 1m 31s and 1m 11s: agent-reported session durations,
not a controlled speed comparison or precise overlap measurement.
The metric-summary handoff explicitly labels its fixtures as synthetic.

### 3. Dashboard before independent verification

![Dashboard with two tasks and verification not run](screenshots/parallel-status-before-verification.webp)

At 11:00 AM, the dashboard records:

| Task | Process | Changed files | Verification |
|---|---|---:|---|
| seed-audit | running | 5 | not run |
| metric-summary | running | 5 | not run |

Their branches are steerdesk-71f324c8fb/seed-audit and
steerdesk-71f324c8fb/metric-summary, with separate directories under
~/steerdesk-parallel/worktrees/. “Running” means the interactive processes remain
open, even after task completion. File counts compare against the recorded base.

**Independent verification is pending in this screenshot.** Completion messages
do not replace the verification commands below. No test counts, passing results,
merge, or research/model evaluation are claimed for these two tasks yet. Source
review is still needed to confirm the agents' claims about which files they touched.

## Prepare

```bash
git pull --ff-only
uv sync
uv run steerdesk -w "$HOME/steerdesk-parallel" init \
  /Users/evelynzhang/DSC180-Capstone --agent claude
uv run steerdesk -w "$HOME/steerdesk-parallel" task create seed-audit \
  --prompt-file examples/prompts/parallel-seed-audit.md
uv run steerdesk -w "$HOME/steerdesk-parallel" task create metric-summary \
  --prompt-file examples/prompts/parallel-metric-summary.md
uv run steerdesk -w "$HOME/steerdesk-parallel" open
```

Initialize only once. If this workspace or either task already exists, do not
recreate it: use task show/status and open to resume.

## Start both tasks

Two Claude panes should appear. In EACH pane, submit:

> Read the file named by STEERDESK_PROMPT_FILE and complete that task now. Save the handoff under STEERDESK_OUTPUT_DIR. Do not commit or push.

Use the mouse or Ctrl-b followed by an arrow key to switch panes. Start the second
while the first works. Keep normal permission prompts enabled and respond to each
pane as needed. SteerDesk shows the prompt but does not submit it automatically
with the configured plain claude command.

Capture a screenshot with both pane labels and both agents' visible activity.
Two idle prompts or two running processes alone do not prove both tasks executed.
These small tasks may finish quickly; no need to slow them down for a screenshot.
If one finishes before the other starts, report that accurately and repeat with
new independent tasks if you need evidence of overlapping execution.

## Verify independently

Detach with Ctrl-b, then d (agents continue running). Run verification only after
each agent finishes editing its own files:

```bash
uv run steerdesk -w "$HOME/steerdesk-parallel" verify seed-audit -- \
  python3 -m unittest discover -s steering/steerdesk_seed_audit/tests -t steering -v
uv run steerdesk -w "$HOME/steerdesk-parallel" verify metric-summary -- \
  python3 -m unittest discover -s steering/steerdesk_metric_summary/tests -t steering -v
uv run steerdesk -w "$HOME/steerdesk-parallel" status
```

Do not assume expected test counts; record actual outputs. Capture the two passed
checks and review each task's diff. A failed check should be fixed in that task's
agent, then independently rerun.

## Inspect isolation and review

```bash
git -C "$HOME/steerdesk-parallel/worktrees/seed-audit" status --short
git -C "$HOME/steerdesk-parallel/worktrees/metric-summary" status --short
```

Check that each agent changed only its assigned directory. New files are listed
as untracked; stage only the assigned source directory to inspect their contents:

```bash
git -C "$HOME/steerdesk-parallel/worktrees/seed-audit" add -- steering/steerdesk_seed_audit
git -C "$HOME/steerdesk-parallel/worktrees/metric-summary" add -- steering/steerdesk_metric_summary
uv run steerdesk -w "$HOME/steerdesk-parallel" review seed-audit
uv run steerdesk -w "$HOME/steerdesk-parallel" review metric-summary
```

Staging does not commit, merge or push. Before committing, ensure no generated
cache files are staged. The final report should include observed changes, tests,
limitations, and screenshots, without presenting fixture data as research findings.

Status: two-agent setup, completion messages and pre-verification dashboard documented. Independent verification and code review pending.
