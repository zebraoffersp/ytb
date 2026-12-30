---
name: quality-gate
description: "Implement tests, run benchmarks, collect real evidence and judge milestone gates. Use when working on the corresponding Genesis V1 component."
---

# quality-gate
Read docs/07-QUALITY-BENCHMARK.md, docs/08-ROADMAP.md before editing; AGENTS.md is binding.

## Procedure
1. Map change to test IDs, create fresh temporary DBs and frozen config.
2. Run actual commands with exit status; collect hashes, timings, memory and raw logs.
3. Check all mandatory gates and distinguish skipped/blocked/fail; no fake metrics or changed assertions.
4. Report benchmark target vs observed, known flaws, deviations and stop at boundary.

## Exit gate
All milestone gates. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
