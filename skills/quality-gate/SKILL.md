---
name: quality-gate
description: "Implement tests, run benchmarks, collect real evidence and judge milestone gates. Use before calling any milestone, change or document done."
---

# quality-gate
Read docs/07-QUALITY-BENCHMARK.md, docs/08-ROADMAP.md before editing; AGENTS.md is binding.

## Procedure
1. Map change to test IDs, create fresh temporary DBs and frozen config.
2. Run actual commands with exit status; collect hashes, timings, memory and raw logs.
3. Check all mandatory gates and distinguish skipped/blocked/fail; no fake metrics or changed assertions.
4. Report benchmark target vs observed, known flaws, deviations and stop at boundary.

5. Changed AGENTS.md, a skill or an ADR: run `python tools/check_package.py`, which includes `tools/check_skills.py`, and update skills/manifest.json. A PASS there says the files fit together, not that the rules are right.
6. The same command is mandatory for every milestone and before every experiment: it also checks every experiment lock and compares the closed record with its Git commit. BLOCKED there is not PASS.

## Exit gate
All mandatory gates of the milestone, with commands and results in its evidence folder.
