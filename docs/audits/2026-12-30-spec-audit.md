# Specification audit before the vertical slice
Date: 2026-12-30. Baseline: Git tags `m0-approved` and `m1-approved`; ADR 0001 to 0003 accepted, 0004 awaiting review.

| # | Finding | Effect | Resolution |
|---|---|---|---|
| 1 | AGENTS.md excluded all story generation; the user now wants it first | Direct conflict | ADR 0006; AGENTS.md updated. Audio, image and video stay excluded |
| 2 | "20 to 30 NPCs" is wanted, ADR 0002 allows 30 or 100 | 20 to 29 are rejected | Use 30; anything else needs a change to ADR 0002 |
| 3 | docs/10 names claim classes observed, inferred, fictional_reconstruction | Differs from OBSERVED, INFERRED, DRAMATIZED | ADR 0006 replaces the names |
| 4 | Debt, betrayal, theft, seasons and conflict appear nowhere in the specification | Cannot be told as facts | Not implemented; ADR required for each |
| 5 | Every specified trust change is positive or decay towards zero | Trust can never become negative; the TRUST rejection cannot occur in a normal run; no rivalry can be observed | Reported. A change needs an ADR |
| 6 | GIFT needs hunger or thirst >= 75, which abundant runs never reach | No help events in the baseline | Reported; scenarios proposed in ADR 0007 |
| 7 | Trait `risk` has no rule | It has no effect on behaviour and must not be used to explain it | Reported |
| 8 | TALK carries no content | Dialogue can never be OBSERVED | ADR 0006, story rule 5 |
| 9 | Event envelopes have no location, before/after state or event ID field | Requested for Story Discovery | Read-only event view, ADR 0005 |
| 10 | Resources are interchangeable units | "The food A gave was what saved B" is not provable from units alone | ADR 0005, item 12 |
| 11 | docs/08 put replay in M3 | M2 now requires it | Rule-mode replay is in M2; replay with a decision journal stays in M3 |
| 12 | tools/check_package.py still prints "Engine NOT implemented/tested" | Misleading text, harmless | Left as delivered: it only checks the handoff package |
