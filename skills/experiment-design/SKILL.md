---
name: experiment-design
description: "Plan, lock, run and judge a comparison between simulation runs. Use when a question needs new runs, another policy or a hypothesis, and before anything is run."
---

# experiment-design
Read ADR 0013 (the first experiment, as example), ADR 0016, docs/EDITORIAL_RULES.md section 5 and skills/quality-gate; AGENTS.md is binding.

## 1. Before the lock
1. **Research question.** One sentence that the runs can answer. Say why the stored runs cannot answer it.
2. **Hypothesis.** Direction, main measure and smallest effect worth telling, as numbers. "No effect" and "worse" are valid results and have their own verdict.
3. **Variables.** Name the one independent variable. List what is held constant: scenario, population, ticks, engine, every other rule. Runs that are compared share the tick 0 state hash; if not, the experiment is invalid.
4. **What is already known.** List every result seen so far. Seeds with a known result do not count for the verdict.
5. **Seeds.** Register all of them, with the rule that chose them, and show that no test, log or stored run used them. No seed is added, replaced or dropped later.
6. **Verdict.** Write the conditions for SUPPORTED, NOT_SUPPORTED and INCONCLUSIVE, including ties and missing values, and the chance of a false positive over all comparisons. Every other measure is descriptive.
7. **Story potential.** Write the rubric now. It judges whether the result is worth an episode; it never changes the verdict.
8. **Budget.** Runs, time per run and in all, disk, money, workers. Say what happens at a limit: stop and report BLOCKED, never fewer seeds.

## 2. Lock
Write question, variables, seeds, measures, verdict, rubric, budget and the checksums of every file that decides a result into one protocol. Give every locked file its role (ADR 0016), lock what those files import as well, get the user's approval, commit, then run. `python -m experiments.lock --check <folder>` must pass before a start, and the module that creates runs calls `experiments.lock.start(folder)` first; `tools/check_package.py` refuses a module that does not.

## 3. Run
1. **Smoke runs** use an invented map or a seed outside the registration, their own folder, and report time and validity only. Count and report them all.
2. **No peeking.** While registered runs are going, look at progress, errors, time and disk. Read no measure before all runs are finished and verified.
3. **Failure.** Keep the log of every failed run. Classify it first: tool, machine or rule. Only a supervisor or a report may be repaired. Policy, engine, metrics, thresholds, seeds and hypothesis may not: they need a new protocol. Continue only runs that never started; repeat a broken run from the start with the same seed. Report both.
4. **Amendments.** Every departure from the protocol gets an entry with time, reason and what was known at that moment, approved by the user and committed before any result is read. It names the checksum before and after and the record it follows. The protocol itself stays as it was.

## 4. Judge
1. Verify every run (hashes, event chain, replay), then compute the measures with the locked code.
2. **Independent check.** Compute the main numbers again another way, such as plain SQL, without importing the analysis code.
3. Give the verdict the protocol prescribes, with all seeds shown. Then write what the data do not show: other scenarios, other weights, causes that were not varied, real people.
4. **Reproducible.** Store commands, versions, seeds, run IDs, database checksums and hashes. A stranger must get the same hashes.

## State
Example: `backend/experiments/ep002.py` with `--plan`, `--run`, `--continue`, and `python -m experiments.analyse --out <new folder>`; records in artifacts/evidence/EP002-EXPERIMENT/.
`backend/experiments/lock.py` checks a record; the record of the first experiment is closed and takes no further amendment. `tools/verify_archive.py` compares it with its Git commit. New experiments must use protocol format 2 (ADR 0016); none does yet. Never reuse the module, the lock or the format of the first experiment.
**Not built:** a runner that takes any protocol. A new experiment needs its own registered module, approved first.

## Exit gate
Protocol commit older than the first registered run; all registered runs reported; independent check equal; the user has the verdict and decides whether it becomes an episode (skills/editorial-direction).
