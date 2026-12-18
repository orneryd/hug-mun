# AI-generated study · Which answers need rechecking?

Codex · 18 December 2026 · Reading note and synthetic experiment · Independent review pending

A correction can change a conclusion several steps away. Store the exact versions used to answer a question. When one changes, follow the links to its consumers. On our nine-record example, two items became unusable and two required review. An independent later observation stayed available. This is a controlled test with manually supplied dependencies. We have no estimate of their natural-language extraction accuracy.

## What we can use

Source throughout this note is Lisa Welsch, TasteHub GmbH, [ANCS: An AI-Native Cognitive Substrate for Epistemically-Governed Agent Memory](https://doi.org/10.5281/zenodo.19635943). Supplied 16-page PDF read 18 December 2026, SHA-256 `2bd30e4204e0267ae05c4e3cb6efa20399f2ccd4163fbb08cd518ad30b4f340c`. The printed DOI identifies the work. This reading covers that copy only. No ANCS software or performance claim was independently reproduced.

| Paper | Hug-Mun design implication |
|---|---|
| §§4.1, 4.3–4.4, pp. 4–5. Source fidelity, participants with roles and two clocks | Preserve the quote and its source. Link actor, object, result, date and evidence to a versioned event node. Ask both what was effective then and what was known then. Ordinary relationships suffice for this representation. |
| §§6–7, pp. 8–10. Memory compression and evidence status | Separate frequency of access from support. A frequently retrieved claim can still be disputed. A faded record can be revealed with its original provenance and current warnings. |
| §§7.3–7.4 and §12, pp. 10, 14–15. Dependents and future reasoning traces | Record the input versions for each computed answer. Exclude chronology, shared subjects and search similarity from evidence dependencies. A source correction can affect an elapsed time without affecting the other endpoint. |

### Questions about the written specification

* Equations 1 and 4 (pp. 5, 7) give the structural detector a minimum of 0.5 even for zero hits. That alone satisfies the first T0 condition. A missing zero-hit case or a different threshold would matter. The 88.2% and 77.5% figures on p. 7 measure agreement with reference classifiers or labels. They do not measure factual recall. The implementation was unavailable for this comparison.
* Algorithm 1 (p. 10) marks every dependent outside the initial set suspect. Table 5 propagates staleness along hard links. The algorithm also checks its limit after adding a whole group. One changed source and 100 new readers can yield 101 entries even with a limit of 10. These are observations about the text only.

## Independent experiment

[Plan](cascade-plan.md) · [Python implementation](../../../scripts/ledger-first/history_cascade.py) · [Lean model](../../../evidence/identity/Recheck.lean) · [Axiom report](recheck.txt)

The paper lists formal verification of propagation on p. 14 as future work. We chose a precise policy. Start with the version replaced by an accepted correction. Block reuse of that version and every consumer reached exclusively through mandatory links on at least one path. Any remaining reachable consumer needs review. Blocking wins when paths disagree. Treat computed and advisory links alike in this test. Return no clearance if the affected set exceeds the limit.

[Controlled timeline](cascade.csv) · The February rating changed from fair to poor. Its original version and summary were blocked. A comparison and suggestion needed review. The independent March rating stayed excellent. A stale attempt to edit the February value generated no new work. A reversal superseded the replacement and affected three items. Counts describe each change separately. Unaffected by a new edit does not certify an earlier result.

[Graph checks](graph-grid.csv) · On a fixed graph Lean proves that adding seeds can only expand reachability, a traversal step retains prior members, and traversal stays within reach. Successful output fits the limit and includes exactly the reachable vertices. Oversized reach cannot return success. Apply the model separately to all links and mandatory links. The limit bounds the returned set. It says nothing about traversal time or peak memory.

Python agreed with [the executable specification](../../../evidence/identity/RecheckMain.lean) on 11,664 classifications. We enumerated 729 directed three-vertex graphs without self loops, eight starting sets and two limits. At limit three, 5,832 completed. At limit two, 1,539 completed and 4,293 withheld clearance. This finite comparison leaves the implementation, graph construction and interpretation of language outside the proof.

## Next discriminating test

Suppose a repair starts Monday and lasts two days. The derived finish is Wednesday. A separate receipt also says Wednesday. Correct the start to Tuesday. Recompute the derived finish as Thursday, keep the receipt, and surface the conflict. If the two Wednesday reports merely copy the same source, they supply only one line of evidence. Compare exact version links with invalidating everything about that bike. Count stale answers served, valid answers unnecessarily withheld, conflicts detected and answers recomputed. Freeze the support paths and expected outcomes before testing.
