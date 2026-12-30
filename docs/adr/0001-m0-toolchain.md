# ADR 0001: M0 toolchain and scaffold choices
Status: proposed, awaiting user review at the M0 gate.

## Context
M0 must lock versions and scaffold the project without global installs. The inventory machine has no python.org 3.12: `py -3.12` exits 103. It does have a registered standalone CPython 3.12.16 x64 (Astral build).

## Options
1. Install python.org 3.12 (needs user permission).
2. Use the installed 3.14 (violates the Python 3.12 constraint and the `python312-mt19937-v1` RNG ID).
3. Create `.venv` from the existing CPython 3.12.16.

## Decision
- Option 3. `scripts/bootstrap.ps1` finds any registered 3.12 through `py -0p`, or takes `-Python <path>`.
- Direct dependencies are pinned exactly. `backend/requirements.lock` has hashes for all transitive packages; `frontend/package-lock.json` locks npm.
- `backend/migrations/001_init.sql` is a byte-identical copy of `spec/schema.sql`, enforced by a test. Each migration runs in one transaction.
- Browser smoke tests use the installed Microsoft Edge, so Playwright downloads no browser.
- Planned simulation modules (`world.py`, `engine.py`, ...) are not created as empty stubs. Unimplemented CLI commands and `benchmark.ps1` exit 3.

## Compatibility impact
None on specs. `.venv` depends on the base interpreter's folder; if that folder is moved or deleted, delete `.venv` and bootstrap again.

## Tests and actual result
See `artifacts/evidence/M0/report.md`.
