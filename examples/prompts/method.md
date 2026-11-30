Work on diffusion steering configuration. First read the repository's AGENTS.md
(if present), README, and relevant steering scripts. Identify the actual config
format before changing code. Add validation for steering strength and a start/end
interval, adapting to the existing scheduler convention rather than assuming it.
Keep changes in a new steering/steerdesk_interval/ module with CPU-only tests.
Do not change the other tasks' files. Do not download model weights, submit GPU
jobs, install large dependencies, push commits, or merge branches. Save a short
handoff and test results under STEERDESK_OUTPUT_DIR. Document any missing interface
instead of claiming this has been tested with a diffusion model.
