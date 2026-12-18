# AI-generated study · What do four days measure?

Codex · 18 December 2026 · Exploratory · Independent review pending

**The source rules recovered 25 of 26 supported numbers with their endpoints on synthetic controls. Requiring Qwen agreement reduced that to 13. Neither method improved local BEAM scores.** The primary experiment produced no direct numeric answers on BEAM. Only six of 200 questions saw a hint.

[Protocol](protocol.md) · [Matched comparison](contrast.md) · [Methods and proof limits](methods.md) · [Ingestion decisions](ingestion.csv)

## The distinction worked

In the [follow-up query test](demo.csv), the launch was always four days late. We changed its timing relative to approval and asked the same questions. The table shows the source-only result through the question parser, Lean and embedded NornicDB.

| Story | How late was launch? | How many days after approval? |
|---|---:|---:|
| Launch six days after approval | 4 | 6 |
| Launch two days after approval | 4 | 2 |
| Approval recorded without a date | 4 | Unknown |

A fourth story contained three different quantities. The parser returned four days of testing, a two-day delay and one week between approval and launch. The model agreement rule withheld the latter two. These are designed sentences with simple names.

## Where the model hurt

| [34 stories, three queries each](controls.csv) | Correct with endpoints / 26 | Unsupported numeric answers / 76 |
|---|---:|---:|
| Model chooses the role, parser supplies available endpoints | 16 | 3 |
| Source patterns alone | 25 | 0 |
| Require model agreement on the whole excerpt | 13 | 0 |
| Require agreement on one sentence, post hoc | 16 | 0 |

The source parser identified all 26 values by type. It withheld one direct answer because a four-day delay had a stated cause but no named delayed task. That was appropriate caution. The model repeatedly chose the wrong direction for before and after. Shorter context changed four predictions across ten changed inputs and recovered three answers. The primary prediction of at least 20 with agreement failed.

## BEAM results

| Local mock credit, 22 questions | Original | Corrected v1 |
|---|---:|---:|
| Earlier epoch packets | 12.5 | 13 |
| Previous observation hints | 11.5 | 12 |
| Neutral quantity hints | 11.5 | 12 |
| Source-only quantity hints | 11.5 | 12 |
| Quantity hints requiring Qwen agreement | 11.5 | 12 |

[Paired grades](grades.csv) · [Comparisons](comparisons.csv) · [Exposure](exposure.csv) · [Four additional questions](extra.csv)

Only two fixed-panel questions showed new hints. In all six exposed questions the model agreed with every visible source label. The two classified arms therefore supplied identical text. Neutral hints also tied on every grade. All three arms scored 4/4 on the exploratory questions with unchanged rubrics. The panel is too small and exposure too low to establish equivalence. Coverage stayed at 169/195 valid source groups by question and 36/59 questions with all parsed dates visible.

Scanning 163,559 user reports yielded 2,297 candidate expressions. The classifier processed 182 selected real expressions. The rules identified 22 possible schedule deviations, one activity duration and no fully supported event gaps. No candidate in that primary pass bound both endpoints. The result measures the limitations of the current syntax and retrieval. It does not establish how many usable facts are in BEAM.

## One concrete improvement

In a separate [source-only check](delay-check.csv), two common constructions tied a delay to a named task. The scan found four reports about three tasks. In 1M-02, user turns 1573 and 1581 resolved to the same task and four-day schedule deviation. An elapsed-time query could not reuse that number. The [original citations](../temporal-observations/README.md) still give no measured interval from sprint completion. These mentions may repeat a single source. The extra grammar did not enter the graded run.

**Next test.** Match the two events named in a question to source clauses before adding any quantity hint. Keep explicit relations when deterministic checks pass. Send unresolved references to a model one clause at a time. Measure ordered endpoint accuracy separately from arithmetic and from mock grades.
