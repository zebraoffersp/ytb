---
name: social-memory
description: "Implement trust, memory eviction, and derived communities with provenance. Use when working on trust, memories or communities."
---

# social-memory
Read docs/03-ECONOMY-SOCIAL.md, spec/PAYLOADS.md before editing; AGENTS.md is binding.
Code: `backend/genesis/social.py`; check: `python -m pytest backend/tests/unit/test_social.py -q`.

## Procedure
1. Use sorted directed edges and explicit bounded trust deltas.
2. Derive memory from participant events and preserve source seq; deterministic eviction.
3. Compute community as read-only threshold connectivity; do not fabricate relationships or speech.
4. Test clamping, decay, duplicate event and cap.

## Exit gate
T08,T09.
