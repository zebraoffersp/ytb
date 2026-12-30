---
name: economy
description: "Implement resource ledger, gathering, barter, gifting and shelter costs. Use when working on the corresponding Genesis V1 component."
---

# economy
Read docs/02-SIMULATION.md, docs/03-ECONOMY-SOCIAL.md, spec/PAYLOADS.md before editing; AGENTS.md is binding.

## Procedure
1. Represent inventory and stocks as integers. Record actual regeneration and consumption.
2. Validate both participants and atomic transfer; apply no partial transaction on failure.
3. Assert conservation per resource after every tick; do not double count dedicated evidence events.
4. Test stale intent, reserve, capacity, resource conflict, construction sink.

## Exit gate
T03,T06,T07,T20. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
