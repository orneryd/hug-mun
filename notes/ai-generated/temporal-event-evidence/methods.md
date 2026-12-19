# AI-generated methods · Event hypotheses and reports

Codex · 19 December 2026 · Exposed development data · Independent review pending

[Findings](README.md) · [Protocol](protocol.md) 162fac5 · [Primary implementation](../../../scripts/ledger-first/event_trial.py) 7c8839e · [Spelling sensitivity](sensitivity.md) 77463da · [Qualifier check](qualifiers.md) d1ca60a

## Design and inputs

Local inspection on 19 December 2026. Reused Hug-Mun 0b15617 [question parser and scoring](../temporal-query-intent/methods.md), [agreement ingestion](../temporal-speech/methods.md), [Luna three-pass outputs and settings](../temporal-specialists/methods.md), [BEAM and BEAM-10M splits, licenses and checksums](../beam-full/methods.md), [corrected-v1 sensitivity view](../temporal-coverage/README.md) and [fictional reports, anchor information and travel rules](../temporal-agreement/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No fresh inference, external grading or real police reports.

The same 2,533 indexed mentions, 29-token local spans within the 129-token ingestion allowance, 16,000-character selector cap and 2,628 candidate appearances per arm were reused. Rebuild and compare the previous [frozen predictions](../temporal-query-intent/exploratory/frozen.csv). Only qualified inputs enter the new policies. Keep the nominated ID, question type, role, scope, offered evidence, match threshold and calendar checks. All three arms share candidate pools. They are dependent measurements. The seven provisional ambiguities came from six questions. No population estimate or independent test is implied. Prior knowledge of the potluck and party examples influenced rule design.

## Implementation

[Source signatures](../../../scripts/ledger-first/event_evidence.py) · [Graph](../../../scripts/ledger-first/event_graph.py) · [Provenance links](results/links.csv)

Create one Evidence node for each mention with an accepted role and link it by SUPPORTS to a provisional Episode. The scoped signature uses a narrow set of explicit pronouns, descriptive content and prepositions. It normalizes reminder phrases, articles and some attendance wording and declines selected recurrence markers. A weak signature receives a unique key. Neither matching days nor shared vocabulary alone creates a link. Event numbers are local to a rebuild. A pronoun is not a verified speaker identifier. Only one of 383 event nodes had multiple reports among 384 eligible records. Cross-turn consolidation therefore contributes one tested BEAM example.

Read links and fields back in a fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) graph with node keys and an epoch constraint at turn zero and the maximum turn. The question-time record set is the original role-filtered Cypher pool. The graph supplies event IDs for those records. No extra reports enter the prompt or answer. Hug-Mun performs grouping. The storage engine is unchanged.

For specificity, prefer candidates containing every remaining stem and an adjacent ordered pair after removing common scheduling terms. If none qualify retain the original set. Keep same-event competitors even if only one text matches. Grouping requires unanimous event ID, stored role and exact calendar fields, including missing years. The nominated report must survive. Disagreement blocks promotion within the eligible group. The identity of an excluded or misclassified report can still be missed. No consensus by majority, inferred year, automatic correction or cross-event attribute transfer. A single event cannot time itself. Applying the [accent check](../../../scripts/ledger-first/event_spelling.py) only at the specificity step does not test normalization throughout ingestion. Keeping the [full suffix](../../../scripts/ledger-first/event_qualifiers.py) reproduced every folded CSV exactly and changed the synthetic probes only.

[Scoring](../../../scripts/ledger-first/event_score.py) joins labels after [prediction freeze](results/frozen.csv). Compare the previous 15 accepted endpoints with 21 in the primary comparison and 20 after normalization. No losses. Four newly matched partial dates and one full date survived normalization. Retrieval remained 66/195 mapped pairs. The [strict numeric](results/calendar.csv) and [expanded wording](results/sensitivity.csv) scorers found 121 and 153 eligible labels respectively per view. Five unmapped questions remain in the 200-question panel. Unanswered cases remain abstentions. Numeric compatibility alone does not prove a correct answer.

[Dispatch](../../../scripts/ledger-first/event_dispatch.py) keeps sighting identity separate from vehicle identity. Ground a retained relay proposal against a named earlier source. Other reports remain distinct provisional origins, including unresolved links. Check the visible group at each cutoff for inconsistent time, place or tag characters. A relay cannot add an independent witness or transfer a vehicle assignment. The authored [route key](../temporal-agreement/routes-key.csv) is read only during scoring. A sighting has no comparable BEAM question. The two grounded relays exercise the common consensus rule. Route answers exactly matched the previous sentence-level check.

## Proof scope and replay

[Seven event theorems](../../../evidence/identity/EventEvidence.lean) · [Two relay theorems](../../../evidence/identity/EventOrigin.lean) · [Axioms](event-evidence.txt) · [Relay axioms](event-origin.txt) · [Tests](../../../scripts/ledger-first/test_event_evidence.py)

Lean checks membership, preservation of competing same-event claims, unanimity, separation of distinct retained events, rejection of conflicting roles or dates, agreement of repeated reports and exclusion of self-intervals. A relay using a different root needs a retained, explicit, earlier citation with a positive root. Reusing a known root cannot add an origin. These results assume truthful input fields. Entity recognition, causal independence, spelling equivalence, tag extraction and database behavior are outside the proof.

Each variant compared Python and Lean on 3,600 endpoint decisions and 40 sighting decisions. The previous answer gate checked 1,800 pairs. A separate executable checked all 20 relay roots. Synthetic checks include 576 input combinations and eight [post-score probes](../../../scripts/ledger-first/event_stress.py). No inferential claim rests on their pass rate.

Apple silicon macOS, Python 3.12.16, Lean 4.23.0, Go 1.27.4, Ruff 0.17.7. Rebuild from private snapshots with these tools on PATH. The linker warned about a duplicate Objective-C library. The [runner](../../../scripts/ledger-first/replay-event-evidence.sh) accepts an optional second argument for a previously rebuilt query-intent directory. The final replay reused the freshly rebuilt prior directory and checked its frozen manifest before recomputing all three variants.

```bash
bash scripts/ledger-first/replay-event-evidence.sh "$(mktemp -d)/study"
```
