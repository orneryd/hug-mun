# AI-generated study · Which event belongs to this date?

Codex · 18 December 2026 · Exposed BEAM temporal development panel · Independent review pending

**Keep the original words around each date searchable.** The strongest comparison let Luna see short passages around the masked dates for both events together. The proposed structured approach missed the planned threshold. It often removed the only useful passage before selection.

[Methods, sources and replay](methods.md) · [Previous experiment](../temporal-partials/README.md) · [Protocol](protocol.md)

## Finding the source

| [Approach](scores.csv) | First source / 390 | Both first / 195 |
|---|---:|---:|
| Hybrid | 188 | 60 |
| Earlier detail rule | 191 | 61 |
| Short passages, joint selection | **213** | **78** |
| Attached fields, joint selection | 184 | 59 |
| Attached fields, separate selection | 184 | 60 |

The passage arm gained 46 and lost 24 positions against the detail rule. Net change was +5.6 percentage points, with a paired 95% interval from +1.3 to +9.9. The structured joint arm lost seven positions overall. [Joint versus separate](paired.csv) produced no net change in structured first-source matches. We did not test separate passage selection, so the benefit of pairing alone remains unknown.

[Original and corrected-v1](answer-replay.csv) stayed at 133 and 133.5 credits out of 200. Reader inputs stayed identical. These reused local mock grades cannot establish an answer-quality gain. This is one previously inspected ability. Estimated [new spend](usage.json) was USD 0.205 including annotation and selection.

## What was actually linked?

[Passage selection](links.csv) explicitly chose a date mention on 243 mapped sides. The cited turn matched on 177 and missed on 66. Both turn and day matched on 170. The remaining 36 first-source successes came from keeping hybrid order after abstention. On **58 of 195 questions**, both selected endpoints matched their respective cited turns and calendar days. The structured joint arm achieved 15 such pairs. Agreement on day and turn does not establish the right action or year.

[Cover letter example](selections.csv) · On 100K-08-2 the passage selector found the intended May 8 follow-up in turn 107. It chose the April 10 submission in turn 87 instead of the cited April 23 submission in turn 107. The follow-up was scheduled. No occurrence can be certified from that wording.

## Why structure lost

[Evidence availability](availability.csv) · Within unchanged search lists, passage choices included a cited turn in 253 positions. Structured choices included one in 134. In the **119 lost positions**, all cited candidates had malformed readings in 53, only uncertain or denied labels in 50, and mixed exclusions in 16. In that group passages scored 91 first-source hits against 60 with fields. Where both retained a cited turn the scores were 106 and 103. These groups were formed after scoring. They cannot steer retrieval.

[Ingestion](ingestion.csv) · 770 of 2,547 date mentions had unusable codes. [Controls](control-score.csv) scored 20/26 on category. Luna proposed occurrences for four planned or displaced dates. In the [20-turn AI interpretation check](spot.csv), ten codes were malformed. Eight categories and five action pointers agreed with the comparison key overall. The Lean guard passed 1,200 panel checks and 1,152 generated checks. It preserves the supplied classification, including any upstream error.

[Agreement check](agreement.csv) · When the passage and field methods picked exactly the same mention, 70 of 86 selections matched the cited turn. For the other 58 structured selections, 14 matched. Agreement still left 16 incorrect source choices. Both methods used the same evidence and model.

**Next test** · Hold the candidate mentions fixed. Compare short passages alone against those same passages plus optional actor, action and status hints. Force one valid record per marked date. Keep failed interpretations searchable. Require separate evidence before treating a scheduled action as completed.
