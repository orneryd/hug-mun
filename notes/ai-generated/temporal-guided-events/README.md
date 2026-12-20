# AI-generated study · When should a reply take up space?

Codex · 20 December 2026 · Reused development questions · Independent review pending

**The speaker matters.** Showing assistant replies recovered all cited turns for 96 of 289 questions that cited at least one assistant message. Reserving that space on every question also displaced useful user evidence. No routing policy won on every measure. These are retrieval checks, not generated answer grades or a new BEAM score.

## Where the timeline loses evidence

Each ordering question had two pages of up to 16,000 characters each. On the same 200 questions, the original discussion-opening method matched wording for **712 of 1,536** expected events. Giving extra weight to reported observations reduced that to 702. Boosting the immediate neighbors of the strongest assertion as well reduced it to 700. The mean change versus the opening control was −1.11 percentage points (95% paired interval −1.85 to −0.41, six wins, 176 ties, 18 losses). Adding neighbors alone after the observation bonus had an uncertain effect. Keep the original control. [Results](order-total.csv) · [Comparisons](changes.csv) · [Per question](ordering.csv)

The following [post-hoc diagnostic](diagnosis.csv) uses source labels at scoring time. Only the first row fits the actual packet. Each later row relaxes a constraint. The increases describe available wording, not achievable recall gains.

| What the scorer can inspect | Strict matches | Additional |
|---|---:|---:|
| Opening packet | 712 | — |
| Every assertion in the same visible reports | 798 | 86 |
| Every assertion in every cited user report | 1,230 | 432 |
| Also join neighboring assertions within each cited report | 1,307 | 77 |
| Combine terms anywhere within each cited report | 1,335 | 28 |

The largest measured gap is finding omitted reports. Even with the final relaxation, 201 events did not meet the word and citation matching rule. Missing overlap does not establish a missing fact. Unrelated strict matches rose from 52 with all individual assertions to 79 with whole-report unions. Larger text blocks can join words that describe different events.

## Replies as directions or evidence

The follow-up linked 163,557 user turns to their immediate assistant replies in isolated NornicDB graphs. We tested how to use those links at the same 32,000-character ceiling. Each cell in the first three numeric columns requires at least one excerpt from every cited turn. A hit does not require that the excerpt answer the question.

| Policy | User only / 1,444 | Includes assistant / 289 | Combined / 1,733 | Strict ordering / 1,536 |
|---|---:|---:|---:|---:|
| Continue down user rankings | 1,219 | 0 | 1,219 | 687 |
| Let replies vote on user rank | 1,233 | 0 | 1,233 | 683 |
| Reserve up to 8,000 characters for replies | 1,209 | 96 | **1,305** | 615 |
| Discussion openings | 1,170 | 0 | 1,170 | **712** |
| Prior replies or joint discussion first, then chronology | 1,223 | 18 | 1,241 | 645 |
| Chronology before joint discussion, after direct reply requests | 1,218 | 18 | 1,236 | 711 |

Reply voting failed to improve strict ordering versus continuation (−0.20 points, −1.65 to +1.28). With a fixed reply allowance, mixed-source coverage included 48 of 69 multi-session questions, 32 of 55 extraction questions, 16 of 163 summaries and neither of two temporal reasoning questions. For ordering, that allowance lost 68 matches against reply voting. [Role checks](replies/roles.csv) · [Strict comparisons](replies/changes.csv) · [Original and corrected versions](replies/suite.csv)

**Why the routing rule failed.** The [question-only replay](route-plan.md) treated joint discussion as a request for assistant testimony. Of 226 packet choices triggered by the speaker rule, 157 involved event ordering. After seeing this, we tested giving chronology priority over joint discussion while preserving direct requests for prior assistant advice. That changed 156 choices, including 155 ordering questions. It recovered 66 strict matches against the prior rule while losing five complete citation sets. It still missed 271 mixed-source questions. This is exploratory and needs unseen questions. [Decisions](routes.csv) · [Policy table](policy.csv) · [Code](../../../scripts/ledger-first/guided_route.py)

Both rubric versions shared all questions, citations and ordering targets. The three corrections did not change aggregate results. Of 2,000 questions, 267 still have no usable source coverage measure, including all 200 abstention questions. Count neither a pass nor a failure from that missing measure. [Original user-only checks](suite.csv) · [Methods and limits](methods.md)

## Fictional police reports

Using all feasible travel histories, the graph identified **11 of 18** direct reports at receipt and **15 of 18** with later evidence. Seven and three respectively remained ambiguous. No wrong links, conflicts or other abstentions. At the last cutoff, 180 histories still fit. The three unresolved reports were r06, r19 and r20. Even a precise time could not guarantee a unique vehicle for any of them. Either the third or fifth identifier character could distinguish candidates in this fixture if accurately observed. Neither was added to the input. [Decisions](police/observations.csv) · [Summary](police/witness.csv)

A separate simulation required both distinguishing positions to agree. At the final cutoff it accepted all seven correct candidate scenarios and withheld all 20 single-error and 41 missing-reading scenarios. Two mistakes pointing to the same wrong candidate defeated it in 10 of 16 double-error combinations. At receipt the corresponding counts were 15 correct scenarios, 36 single errors withheld, 81 missing withheld and 18 wrong acceptances in 24 double-error cases. These are enumerated possibilities, not rates observed in the reports. [Simulation](police/two-fields.csv) · [Formal assumptions](../../../evidence/identity/GuidedObservations.lean)

## Next decision

Test whether a question requests an assertion by the user, prior advice from the assistant or a jointly discussed event. Retrieve the role that supplies each requested fact. Compare to the strongest fixed policies separately on ordering and mixed-source coverage. Keep uncertain identities unresolved unless new evidence distinguishes them.
