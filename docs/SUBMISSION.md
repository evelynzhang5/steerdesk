# DSC190 final-project submission checklist

Assignment: https://github.com/dsc-courses/dsc190-tools-2026-fa/tree/main/assignments/final_project

Option: **ade**. Due December 9, 2026; late deadline December 10.

## Implemented

- Public source repository and separate development milestones.
- Useful diffusion-research task/worktree workflow.
- Parallel tmux terminals, persisted task prompts and base commits.
- Live process/status inspection, base-aware review, verification logs.
- Dedicated research output directories and artifact references.
- Reproducible CPU demo and automated tests.
- `docs/index.html` project walkthrough and a real terminal status screenshot.

## Before submitting

1. In repository **Settings → Pages**, choose **Deploy from a branch**, `main`,
   `/docs`, then Save. The GitHub connector cannot configure Pages settings.
   Wait for publication and check https://evelynzhang5.github.io/steerdesk/
   in a signed-out browser. Do not submit a URL that still returns 404.
2. The first real agent session is documented: interval-check, commit 8948562,
   five files and independent passing verification. Next run the two-agent
   walkthrough in [PARALLEL_DEMO.md](PARALLEL_DEMO.md).
3. Add screenshots of your side-by-side agents and review/verification workflow
   to `docs/screenshots/`. Update `docs/index.html` to show them with captions.
   The page now includes both the synthetic demo and Evelyn's real-agent status
   screenshot. A screenshot of two agents working concurrently is still needed.
4. The first-session paragraph is included. Add the parallel session's actual
   results after verification. Do not claim GPU/model evaluation unless performed.
5. Check the latest GitHub Actions result and all page links.
6. Copy `submission.example.txt` to `submission.txt`, confirm both URLs, and upload
   that plain-text file to Gradescope.

The ADE option does not require grader installation or deployment of the terminal
app. The Pages walkthrough must describe appearance, tools, workflow, and agent
roles and include screenshots. The project page is not a replacement for a
working environment.
