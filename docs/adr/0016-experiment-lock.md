# ADR 0016: lock and amendments of experiments
Status: **approved by the user** on 2026-12-31, option 1. Built and tested; no experiment uses format 2 yet, and `backend/experiments/ep002.py` is unchanged. The independent reviewer has confirmed the last part (P0-2, commit 1b917bb), as the user reports on 2026-12-31.

## Context
The independent review (REVIEW.md, P0-2) found that `ep002.check_lock` takes every entry of `amendment.json` as true. Confirmed on a copy: a changed engine and a changed policy with a false `sha256_before` are accepted.
The record of EP002 itself is sound: both amended files match before and after, and the parts that plan, count and judge are the same as in the locked commit (`artifacts/evidence/REVIEW-REMEDIATION/audit_lock.txt`).
`ep002.py` is one of the 31 locked files. Correcting it there would need a new entry in the closed record of EP002.

## Options for EP002
| | Option | For | Against |
|---|---|---|---|
| 1 | **Close the record; check it from outside** | nothing historical changes; any change is found | the old function stays in a file that is no longer meant to run |
| 2 | Amend `ep002.py` once more, so that it calls the new check | one check only | changes a closed record after the results are known, to protect it |
| 3 | Edit `ep002.py` without a record | none | breaks the lock |

Chosen: option 1. All 38 runs are done and none may be repeated, so the file has nothing left to start.

## Decision
1. **EP002 is closed.** `lock.py` holds the checksums of its protocol, registration, approval and amendment. Any other content is refused, and so is a further amendment. A test checks the real record with every test run.
   Its reference is not a checksum that can be edited, but Git commit `9c78762`: `tools/verify_archive.py` hashes the commit, its trees and the 142 files again, without using `lock.py` or `ep002.py`. The commit is also on GitHub and, with a manifest, on another disk.
2. **New experiments use `genesis-experiment-protocol-v2`.** Every locked file has a role.

| Role | May be amended |
|---|---|
| engine, config, registration, policy, hypothesis, metrics, threshold, seeds, lock | never; needs a new protocol under a new name, approved again |
| supervisor, report | yes, by an approved amendment |

A file with code of both kinds counts as immutable. `backend/genesis/`, `backend/app/`, `spec/` and the lock itself are immutable whatever role is written.
3. **Amendments** are files `amendments/0001.json`, `0002.json`, without gaps. Each names the checksum of the record before it, starting with the protocol, so none can be changed, removed or inserted later without breaking the chain.
4. **Fields:** reason, time, what was known at that moment, what stays, scope, and for every file the checksum before and after. `sha256_before` must be the checksum that was valid until then.
5. **Statements:** a protocol of format 2 names hypothesis, policies, seeds, metrics and thresholds. Any change of them ends its approval and its amendments.
6. **Approval:** each protocol and each amendment has its own approval file with its checksum, who approved, when and in which words. The approval is not older than the amendment. A name that is plainly a program is refused.
7. **Paths** are plain, relative and exact. A path that is not in the protocol is refused.
8. **Start.** A module that creates the runs of an experiment calls `experiments.lock.start(folder)` first. It accepts format 2 only; the closed record starts nothing.
9. **Gate.** `tools/check_package.py` fails when a record does not hold, when a protocol of the first format or a copy of the closed one appears, when results have no protocol, when a module creates runs without `lock.start`, or when it uses `ep002` or `check_lock`. It also runs `verify_archive`. Missing data, Git or commit means failure, never PASS.

## Limits
- A checksum shows that something changed, not who changed it. Someone who can write to the repository can also write an approval, edit `lock.py` or the commit ID in `verify_archive.py`. Protection against that is a copy kept elsewhere and a person who compares.
- The gate reads names in the source. It finds a forgotten call, not one that is hidden on purpose. `genesis.cli` can still make single runs by hand; they belong to no experiment.
- `ep002.py` can still be called by its own command. It knows only its registered runs, and refuses while their databases exist.
- Roles are given by a person. The tool finds a missing role, not a policy file that is called a supervisor outside the fixed folders.
- What a locked file imports is not worked out. For EP002 four imported files were not locked: `backend/cinema/bundle.py`, `backend/story/diagnosis.py`, `backend/app/persistence/migrations.py`, `backend/experiments/__init__.py`. They are unchanged since the lock. A new protocol should lock what it imports; checking that by program is not part of this decision.

## Tests
`backend/tests/unit/test_experiment_lock.py`: damaged synthetic records, changes on a copy of EP002, and the real record. `backend/tests/unit/test_lock_gate.py`: ways around the lock, a valid new experiment, a damaged archive, a policy changed together with all checksums, and missing Git. Results: `artifacts/evidence/REVIEW-REMEDIATION/`.

## Compatibility impact
None on engine, databases, golden hashes, or the record and results of EP002. No new dependency. Cost 0 USD.
