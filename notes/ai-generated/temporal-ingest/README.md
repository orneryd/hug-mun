# AI-generated study · Can better date labels recover missing events?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Qwen classified dates more like the reviewer. It did not increase cited evidence coverage.** The importer often had no dated candidate for the cited event. The graph groups reports by role or measured property. Neither condition establishes a common entity.

[Methods and reproduction](methods.md) · [Protocol](protocol.md) · [Coverage](coverage.csv) · [Comparisons](comparisons.csv) · [Local grades](grades.csv)

## What reached the reader

All 200 BEAM temporal questions used a 16,000-character ceiling. Three had duplicate source mappings and two lacked usable mappings. The denominator below is 195. A hit means every cited group had at least one turn in the packet. A clipped turn can still omit a crucial detail.

| Candidate policy | Rules | Qwen-assisted |
|---|---:|---:|
| Previous cached hybrid packets | 166 | 166 |
| Repacked user evidence with ingestion hints | 167 | 167 |
| Also traverse report links | 169 | 169 |
| Also rank by access promotion | 169 | 169 |
| Exploratory addition of direct keyword and vector candidates | 172 | 172 |

[Source exposure](exposure.csv) helps explain the tie. Of 390 cited groups, 161 had a report with a supported full date and 60 contained a report selected for model review. Qwen changed the label on a cited source for 21 questions. Such a source was in the final packet on 18. Changing a report label can change which other reports follow it. Among 195 eligible questions, 103 changed the set of selected turns and 122 changed the rendered text. These changes need not involve a cited event. Of 59 questions with two or more annotated dates, both arms displayed all the dates on 36. Dates may refer to other events.

The [rules trace](rules-trace.csv) and [Qwen trace](qwen-trace.csv) each cover 600 live snapshot traversals on 9,733 nodes. The arms created 8,379 and 8,367 ordinary report links. Traversal changed 144 and 155 of 200 packets respectively. Promotion changed 20 and 16. The [64 control pairs](live.csv) passed historical visibility, non-overlap, gap and ON ACCESS checks. These are checks of report history. They do not prove effective-time correctness on BEAM.

## Classification

The repaired parser [replayed](stores.csv) 562,458 numeric spans. [All six known mistakes](regressions.csv) were corrected. Two rates retained their denominators. Four unsupported claims were withheld. Admission fell from [6,301](../measure-bindings/README.md) to 5,759. Five of 15 earlier dated candidates had represented weeks, months or years as counts. These were withheld. Precision and recall over all numbers remain unknown.

Of [4,266 dated user reports](classification.csv), Qwen reviewed 745 individually and changed 390 classifications. All replies parsed. On a [masked check](role-check.csv) from 24 conversations, rules agreed with Codex on 11 and Qwen on 22. Removing four cases marked uncertain before comparison, agreement was 9/20 and 20/20. The [reviewer](role-plan.md) is a model that also wrote the experiment. These figures measure agreement only.

## Answer trial

[Local grades](grades.csv) on 22 prompts from 11 conversations, including three selected for label corrections. Qwen answered 32 distinct packets for 44 paired records, all without truncation. Gemma graded 33 distinct inputs. Identical inputs reuse saved output. No paid calls. Hosted Luna ingestion was withheld pending spending approval. The earlier Luna answer trial cannot substitute for an ingestion comparison.

| Gemma points | Original | Corrected | Other eight conversations, either version |
|---|---:|---:|---:|
| Rules | 12.5/22 | 12.5/22 | 8/16 |
| Qwen-assisted | 11.5/22 | 12/22 | 7/16 |

With corrected labels Qwen-assisted ingestion won once, lost once and tied 20 times. The paired difference in mean credit was −2.27 percentage points, with a descriptive 95% interval of −13.64 to +6.82. This small selected panel does not establish a winner.

We checked the three [corrected durations](../temporal-coverage/README.md) in the saved responses. Both arms gave 60, 47 and 11 elapsed days or their equivalents. Gemma raised credit for the leap-day example from 0.5 to 1 in both arms. On the 60-day answer from rules it reduced credit from 1 to 0.5 despite correct decimal weeks. The Qwen-assisted answer additionally gave whole weeks and remaining days and retained full credit. A label change can affect how the judge treats equivalent expressions.

On 100K-04-2, both packets contained the two problem sets. The reference compares their sizes, giving 12 minus 10. The rules answer mentioned both interpretations and ended on two. The assisted answer used the later set size of 12. The question also admits a reading about work completed between milestones, which two distinct set sizes cannot establish. No new label was changed. Test explicit comparison versus elapsed counts and deterministic calendar arithmetic separately from retrieval.

## Where to look next

For the rules arm, the [26 missed questions](misses.csv) split into three groups. Five could be covered by including the separate search lists, nine more by reaching additional indexed reports, and 12 still needed a source outside these pools. No miss was solely due to packing. The [exploratory union](union-plan.md) recovered four and displaced one on the rules arm. Test that change on new conversations before adopting it. For ingestion, the next useful test is whether the importer can recover the event behind a partial or relative date while retaining the supporting quote and uncertainty.
