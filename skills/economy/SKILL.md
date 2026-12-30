---
name: economy
description: "Implement resource ledger, gathering, barter, gifting and shelter costs. Use when working on resources, gathering, trades, gifts or shelters."
---

# economy
Read docs/02-SIMULATION.md, docs/03-ECONOMY-SOCIAL.md, spec/PAYLOADS.md before editing; AGENTS.md is binding.
Code: `economy.py`, `actions.py`, `invariants.py` in backend/genesis/.

## Procedure
1. Represent inventory and stocks as integers. Record actual regeneration and consumption.
2. Validate both participants and atomic transfer; apply no partial transaction on failure.
3. Assert conservation per resource after every tick; do not double count dedicated evidence events.
4. Test stale intent, reserve, capacity, resource conflict, construction sink: `python -m pytest backend/tests/unit/test_economy.py backend/tests/unit/test_actions.py -q`.
5. No money, debt or theft: they are not in the engine and need an ADR.

## Exit gate
T03,T06,T07,T20.
