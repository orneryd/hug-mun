# AI-generated study · Can one phase start where the previous phase ended?

Codex · 18 December 2026 · Exploratory · Independent review pending

**Yes, given a supported immediate handoff.** Two weeks fixes the length. It does not fix the start. Two controlled handoffs worked after separating start recognition from the evidence for continuity. No real BEAM handoff met the strict requirements.

[Protocol](protocol.md) · [Methods, sources and proofs](methods.md) · [Scores](grades.csv) · [Paired changes](changes.csv)

## Reader comparison

| Ingestion and query | Original / 22 | Corrected v1 / 22 |
|---|---:|---:|
| Prior milestone hints | 12 | 12 |
| Milestones with Cypher result or unresolved warning | 12.5 | 13 |

Qwen 35B answered and local Gemma graded 22 questions from 11 previously seen conversations. This is a mock comparison. Of 42 unique answer requests, 20 were new. Of 48 unique grading requests, 23 were new. No paid calls. [Paired differences](comparisons.csv) were +2.27 percentage points on original labels and +4.55 on corrected labels. Descriptive 95% intervals were 0 to +6.82 and 0 to +11.36 respectively.

**Both improvements occurred on unresolved questions.** Qwen qualified estimates about planned completion in 1M-04-1 and 100K-01-1. The latter improved only on corrected labels. The three panel questions receiving numeric answers tied. The warnings, changed excerpts and judge sensitivity are plausible explanations. There is no evidence here that automatic arithmetic increased the reader score. The meeting example still produced a speculative seven days despite the caveat.

## Where the calculation worked

[All 200 question decisions](decisions.csv) stayed within the 16,000-character evidence cap. The syntax rules routed 138. Cypher withheld a number on 129 and returned nine elapsed-day calculations. The other 62 retained their original packets. The same 169/195 eligible packets covered every cited group and 36/59 showed all parsed dates in both arms. [Coverage](coverage.csv) counts turn presence, including clipped turns.

[Direct audit](direct.csv) found nine matching ending sources and seven matching starting sources. Six of nine numbers agreed with original labels and seven with correction v1. All seven with both cited groups matched the corrected numbers. This is selective coverage of 9/200, not a general accuracy estimate. January 21 to February 1 gives 11 elapsed days, correcting the original 12 in 10M-03-2. In 1M-13-1 and 10M-04-1, a related event won the start match. Arithmetic on that event returned zero and four days instead of 16 and 13.

## Ingestion and transfer

- [Single reports](intervals.csv) supplied 71 BEAM candidates. Qwen proposed 50 plans, 11 starts, four relative offsets and six unresolved cases. The restrictive observed-state parser admitted none. Rejection does not establish that the text lacked an answer.
- [Cross-report diagnostic](handoff.csv) found 42 undated duration reports immediately following a dated user report. Blindly inheriting that day would assign 42 starts. None cleared the narrow named-project handoff check. These are unverified assignments, not 42 proven errors.
- One explicit schedule in 1M-25 turn 213 supported a projection. March 18 plus six weeks gives an exclusive end on April 29, 2024. No completion was recorded. Repeated duration mentions in 500K-14 turn 113 prevented a similar projection.
- In synthetic controls Qwen labelled both explicit handoffs as direct starts and once proposed a handoff across projects. [Post hoc replay](extension.md) let the text establish continuity when Qwen identified a start. It recovered [both 14-day examples](overlap.csv) and changed no other decisions. In the cross-report example, design ended March 1 and testing immediately followed. The inferred interval includes March 1 through March 14 and excludes March 15. The examples informed the rule.

## What the proof establishes

Lean checked 19 new theorems. The executable checks agreed with Cypher on 80 single-report inputs including controls, 200 endpoint pairs and 50 extension inputs. The typed rules protect arithmetic, ordering, provenance and scope under supplied assumptions. The language-to-record step can still select the wrong date or miss a valid handoff.

The next test should separate three judgements at ingestion. Identify the status, establish which entity it belongs to, then independently classify whether the transition was immediate, delayed or unknown. Evaluate those decisions on unseen paired examples with real gaps and overlapping projects. At query time compare a hard refusal to emit an unsupported duration with the current advisory warning.
