# AI-generated study · Can three decisions recover a missing handoff?

Codex · 18 December 2026 · Exploratory · Independent review pending

**The separate prompts recovered both previously missed handoffs. They also lost two direct starts across 26 controls. No BEAM answer score changed.** The original single-label classifier was weaker on handoffs. The earlier deterministic fix already handled the controlled cases.

[Protocol](protocol.md) · [Methods, sources and proof scope](methods.md) · [Ingestion decisions](ingestion.csv) · [Paired grades](grades.csv)

## Did it work on the controls?

| Method | Earlier positives / 4 | New positives / 4 | False admissions / 18 |
|---|---:|---:|---:|
| Single label | 2 | 2 | 0 |
| Single label with earlier overlap rule | 4 | 4 | 0 |
| Source patterns alone | 4 | 4 | 0 |
| Independent identity, status and timing | 3 | 3 | 0 |

All admitted positive examples had the expected exclusive stop. The new method accepted all five genuine immediate handoffs and one of three direct starts. For example, testing immediately after design ended on March 1 produced a March 15 exclusive end for a two-week interval. When a report instead said testing began directly on February 23, the model proposed a handoff with no supported predecessor. The gate withheld the interval. The [examples](expected.csv) were deliberately constructed. The source patterns are narrow and do not demonstrate general language understanding.

## What happened on BEAM?

| Local mock points | Original / 22 | Corrected v1 / 22 |
|---|---:|---:|
| Previous Cypher control | 12.5 | 13 |
| Independent classification | 12.5 | 13 |

[Exposure](decisions.csv) reached 35/200 temporal packets and 7/22 in the panel. Seven new reader calls and seven new local grades were needed. Fifteen panel inputs were identical to the control. [All 22 paired grades](changes.csv) tied under each rubric version. The descriptive bootstrap interval is zero to zero because there was no observed variation in the paired scores. It cannot establish equivalence. No paid calls or official scoring.

[Coverage](coverage.csv) stayed at 169/195 eligible questions with every cited source group and 36/59 with all parsed dates. The maximum was 16,000 evidence characters. The previous retrieval and endpoint choices were fixed. The [paired comparison](comparisons.csv) therefore measures changes from adding tentative ingestion hints to the existing evidence.

Among 71 dated reports and 42 adjacent pairs, 28 received model labels consistent with a same-subject actual start or handoff. No candidate passed all checks. This is abstention, not 28 proven errors. The previous six-week course projection in 1M-25 also disappeared because the timing classifier called it a handoff. No observed completion was inferred. The meeting question still drew a speculative seven-day answer even with a warning.

## What changed the most

The timing prompt included the instruction “Prefer H over S for that case.” H means an immediate handoff. The model selected H on 133/139 inputs, including 108/113 BEAM candidates. It even selected H for all 12 new controls. Identity labelled all 12 as the same subject, including examples with different project names. Independent calls do not guarantee reliable labels.

[Post hoc sensitivity](sensitivity.csv) held the evidence fixed for 26 controls and 20 BEAM candidates. Only the timing prompt changed.

| Intervention | Timing labels changed / 46 | Handoff predictions / 46 | Valid control intervals admitted / 8 |
|---|---:|---:|---:|
| Primary prompt | 0 | 44 | 6 |
| Reverse definition order | 29 | 16 | 8 |
| Reassign letters, then decode | 9 | 38 | 5 |
| Remove the priority sentence | 30 | 15 | 8 |

No variant admitted any of the 18 invalid controls or any observed interval on the 20 BEAM candidates. Reversing order changed all 20 BEAM timing decisions. Removing the priority sentence changed 19. The same source checks remained active. Correct final admission on all controls does not establish correct model reasoning. The [diagnostic](sensitivity.md) was prompted by the observed skew and receives no BEAM credit.

## What the proof covers

The [11 new Lean theorems](../../../evidence/identity/Axes.lean) establish the gate's behavior given supplied facts. Lean and embedded NornicDB agreed on 139 primary records, 240 combinations of labels and source patterns, 417 baseline comparisons, and 138 sensitivity records. These are 934 checks with reused inputs. The parser, model and database engine are outside the proof.

**Next test.** Require each proposed link to cite its subject, triggering phrase and time anchor. Ask separately whether an actual start is stated, whether a previous phase is known to have ended, and whether an immediate handoff is explicit. Keep uncertain links provisional. Measure recall on independently annotated real transitions and false transfers across similar entities. Include the source-only baseline and vary answer order before choosing a prompt.
