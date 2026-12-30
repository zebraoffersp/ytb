# ADR 0016: lock and amendments of experiments
Status: **proposed**. Needs the user's approval. The check described here exists and is tested (`backend/experiments/lock.py`), but no experiment uses format 2 yet, and `backend/experiments/ep002.py` is unchanged.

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

Proposed: option 1. All 38 runs are done and none may be repeated, so the file has nothing left to start.

## Decision
1. **EP002 is closed.** `lock.py` holds the checksums of its protocol, registration, approval and amendment. Any other content is refused, and so is a further amendment. A test checks the real record with every test run.
2. **New experiments use `genesis-experiment-protocol-v2`.** Every locked file has a role.

| Role | May be amended |
|---|---|
| engine, config, registration, policy, hypothesis, metrics, threshold, seeds, lock | never; needs a new protocol under a new name, approved again |
| supervisor, report | yes, by an approved amendment |

A file with code of both kinds counts as immutable. `backend/genesis/`, `backend/app/`, `spec/` and the lock itself are immutable whatever role is written.
3. **Amendments** are files `amendments/0001.json`, `0002.json`, without gaps. Each names the checksum of the record before it, starting with the protocol, so none can be changed, removed or inserted later without breaking the chain.
4. **Fields:** reason, time, what was known at that moment, what stays, scope, and for every file the checksum before and after. `sha256_before` must be the checksum that was valid until then.
5. **Approval:** each protocol and each amendment has its own approval file with its checksum, who approved, when and in which words.
6. **Paths** are plain, relative and exact. A path that is not in the protocol is refused.

## Limits
- A checksum shows that something changed, not who changed it. Someone who can write to the repository can also write an approval or edit `lock.py`. Protection against that is the Git history and a person who reads it.
- Roles are given by a person. The tool finds a missing role, not a policy file that is called a supervisor outside the fixed folders.
- What a locked file imports is not worked out. For EP002 four imported files were not locked: `backend/cinema/bundle.py`, `backend/story/diagnosis.py`, `backend/app/persistence/migrations.py`, `backend/experiments/__init__.py`. They are unchanged since the lock. A new protocol should lock what it imports.

## Tests
`backend/tests/unit/test_experiment_lock.py`: 39 damaged synthetic records, seven cases on a copy of EP002, and the real record.

## Compatibility impact
None on engine, databases, golden hashes, or the record and results of EP002. No new dependency. Cost 0 USD.
