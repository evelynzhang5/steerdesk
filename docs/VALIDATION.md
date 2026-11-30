# Validation

Tests use disposable Git repositories with paths containing spaces. They check
worktree isolation, pinned base commits, committed/uncommitted review, duplicate
and unsafe names, invalid refs, non-destructive reinitialization, artifact paths,
and verification success/failure/missing commands.

The tmux integration test starts four deterministic worker processes across two
windows. It checks completion, reopening without duplicate runs, and explicit
restart. These are test workers, not LLM agents. GitHub Actions installs tmux and
runs this test on Python 3.10 and 3.12.

The development host blocks tmux socket creation (`Operation not permitted`), so
live tmux validation must run in CI or on a normal local terminal. No successful
interactive LLM run is claimed by the fixture tests.
