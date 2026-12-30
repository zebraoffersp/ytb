# M0 evidence report
Milestone: M0. Date UTC: 2026-12-30. Overall: **PASS**, awaiting user approval.
Commit: none (the folder is not a Git repository). Engine: `0.0.0-m0-scaffold`; no simulation exists.
Config: `spec/config.default.json` (mode `rule`). No model was called or downloaded.

## Environment
Windows 11 Pro 10.0.26300; i7-14700KF; 31.8 GB RAM; RTX 4060 Ti 16 GB (driver 610.88, unused); E: 657 GB free.
Python 3.12.16 x64 (Astral build; SQLite 3.53.1); Node 24.14.0; npm 11.9.0; Git 2.53.0; PowerShell 5.1.26100.
Package versions: `logs/pip_freeze.log`, `logs/npm_ls.log`.

## Gates
| Gate | Status | Evidence |
|---|---|---|
| Actual tools inventoried | PASS | Environment above |
| Package checker | PASS | logs/package_check.log |
| Versions locked, install from lock in a clean copy | PASS | logs/direct_1..4, logs/clean_bootstrap_script.log |
| Initial migration in temporary databases | PASS | logs/schema_check.log, pytest.xml |
| Pytest smoke (22 passed, 1 warning) | PASS | logs/pytest.log, pytest.xml |
| Offline default config | PASS | test_default_config_is_offline_rule_mode |
| Frontend typecheck and build | PASS | logs/frontend_build.log |
| Browser smoke in Edge (2 passed) | PASS | logs/frontend_smoke.log |
| dev.ps1 starts on loopback, cleans up API | PASS | logs/dev_script.log |
| .ps1 scripts where process policy allows them | PASS | logs/clean_test_script.log |
| .ps1 scripts under this machine's default policy | BLOCKED | logs/ps1_default_policy_blocked.log; direct commands in README pass without them (logs/direct_*) |
| T01-T23, benchmarks | NOT_RUN | Belong to M1-M5 |

Commands, UTC start, exit codes and elapsed times: `commands.log`, `results.json`. Reproduce with the commands in README.

## Changed files
Added `backend/`, `frontend/`, `scripts/`, `docs/adr/0001-m0-toolchain.md`. Edited `README.md` and `.gitignore`, the only two files
that no longer match SHA256SUMS.txt (logs/handoff_checksums.log). Specs and tests from the handoff are unchanged.

## Known issues
1. `.venv` depends on the Python in `C:\AI\qwen-teacher\tools\python`, which belongs to another project.
2. Starlette warns that `httpx` with its TestClient is deprecated. Tests pass; dependency left unchanged.
3. `artifacts/` is ignored by `.gitignore` (handoff rule), so this evidence would not be committed.
4. Pressing Ctrl+C in dev.ps1 was not tested; cleanup was tested by ending the Vite process.

## Next
Wait for approval, then M1 per docs/08-ROADMAP.md.
