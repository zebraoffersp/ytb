# ADR 0014: originality by meaning and by cause
Status: proposed on 2026-12-30. Not approved; nothing is implemented. Thresholds of ADR 0011 stay as they are.

## Context
Today four numbers are compared: wording, order of events, shared events, wording of the contribution. Two gaps follow.
- The same content in other words gives a low wording score.
- Order is not cause. Two stories with the same causes in another order look different; two with the same order and other causes look alike.

Known pair: EP001 V1 and V2 give wording 0.269, order 0.848, shared events 0.824, contribution 0.1.

## Options for meaning
| | Option | For | Against |
|---|---|---|---|
| 1 | Language model on this computer | general | the contract forbids downloading or running one |
| 2 | Embeddings from a cloud provider | general, cheap | sends scripts out, costs money, may change over time; not allowed now |
| 3 | **Compare proven claims** | no model, repeatable, explains itself | sees only what has a proof; blind to tone and to QUESTION lines |

Decision proposed: option 3. Option 2 may be proposed later in its own ADR.

## Decision
1. **Claim similarity.** Every sentence already carries checks. A claim is the check name with roles instead of names: `takes_last(rival, spring)` rather than `takes_last(77134, npc-051, tile)`. Roles come from the cast; numbers fall into coarse groups.
   Score: shared claims divided by all claims of both (weighted Jaccard), where rare claims in the registry weigh more. With fewer than three episodes all weights are 1.
2. **Causal graph.** Nodes are claims with roles. Edges come only from the approved causal chain of the brief and from checks that state a cause: `redirected`, `thirst_drains`, `rest_blocked_by`, `cannot_walk_or_gather`. Order alone never makes an edge.
   Score: shared labelled edges and two-edge paths divided by all of both. The report lists the shared edges, so a person can disagree.
3. **Shadow first.** Both numbers appear in the report as `advisory` and change no verdict. Making them count needs a new approval, after at least five episodes and at least ten pairs judged by a person who had not seen the scores.
4. **Revision or new episode.**

| | Revision | New episode |
|---|---|---|
| ID | same `EPnnn`, next `Vn` | new `EPnnn` |
| Central question | the same | another one |
| Compared with | report only, never counted as a second episode | release candidate of every other episode; all their revisions are reported |
| Publishing | one per episode ID | one per episode ID |

   A new ID with the same run, the same hero and at least 80% shared events is labelled POSSIBLE_REVISION and needs a person. 80% is the present reject limit for shared events, used here as a label only.
5. **Experiments.** Three policies on one seed share the start, not the events. Shared events are counted per run ID, so EP002 is judged by question, claims and causes.

## Limits
No comparison with videos, books or channels of others. A low number is not proof of originality. Claims depend on how finely proofs are written.

## Tests
Renamed residents and other seeds give 1.0; reworded text with the same proofs gives 1.0 for claims; the same events with another cause lower the causal score; verdicts of all present cases stay the same.

## Compatibility impact
New optional fields in originality reports. Existing reports and verdicts stay valid. No new dependency, no request outside.
