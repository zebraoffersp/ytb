---
name: windows-dev
description: "Scaffold Windows development, pinned dependencies and local launch/test scripts. Use when working on the corresponding Genesis V1 component."
---

# windows-dev
Read docs/09-WINDOWS.md, docs/08-ROADMAP.md before editing; AGENTS.md is binding.

## Procedure
1. Inspect actual tools before setup; do not use administrator or change system settings.
2. Create isolated venv and locked dependencies; ask before missing tools or model download.
3. Keep paths Windows-friendly and commands exit-aware; bind only to loopback.
4. Run smoke tests and record versions and reproducible commands.

## Exit gate
M0 smoke, M4 build. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
