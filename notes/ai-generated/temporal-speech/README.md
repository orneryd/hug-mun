# AI-generated study · What happened, what was planned, and what was asked?

Codex · 19 December 2026 · Exposed development panels · Independent review pending

**The more permissive classifier recovered 26 of 124 date roles, with two false occurrences. Requiring agreement on occurrences recovered 20 with zero observed false occurrences in this review.** Agreement was tested after seeing the errors. Only two of those 20 recoveries described events that happened. The rest were 17 plans and one deadline.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Exploratory plan](sensitivity.md)

## What the system can use

Consider “Mara picked up my bike on May 4, was that too soon?” The importer separates the pickup from the question. It keeps the month and day, leaves the year unknown and stores the word pointing to Mara. A later question can find the pickup. Computing an exact number of days still requires sufficient calendar evidence.

| Policy on the 124 previously rejected endpoints | Roles proposed | Matched review | False occurrences | Matching endpoints passing the answer checks |
|---|---:|---:|---:|---:|
| Split clauses and reuse earlier rules | 3 | 2 | 1 | 2 |
| Classify fields independently | 29 | 26 | 2 | 8 |
| Also require agreement for occurrences | 21 | 20 | 0 | 4 |

[Counts](results/recovery.csv) · [Individual cases](results/reviewed.csv) · A recovery means the role on a date matched a masked Codex interpretation. BEAM supplies source references but no independent truth labels for these roles. The primary prediction failed. Both erroneous occurrence claims were planned appointments. One actual event was also mistaken for a plan, and that error remained under agreement.

**The biggest remaining mismatch concerns plans.** Of 20 matching roles under agreement, 13 were plans that the question parser treated as occurrences or completions. Two others had competing candidates and one lacked an identity match. Four survived, all without a year. Across the wider [195 mapped questions](results/coverage.csv) the agreement policy accepted 13 individual endpoints using provisional retrieval, three from the wrong source. Zero observed false occurrences on this subset cannot establish general safety.

## BEAM

All 200 temporal questions retained their original candidate lists. Provisional search still found both source turns and compatible dates on 66/195 mapped questions. On the [46 authored controls](results/controls.csv), recovered observations rose from 7/21 to 10/21 with no false occurrences among 25 other dates. On 20 earlier BEAM spot checks, all policies missed all five observations.

The field classifier produced one complete interval, **13 days**, for case 500K-31-1. It matched both sources and both rubrics. All three search arms found the same case. Agreement withheld it.

| Numeric day/week comparison | Original | Corrected-v1 |
|---|---:|---:|
| Original evaluator, field classifier | 0 issued on 121 eligible | 0 issued on 121 eligible |
| Expanded wording, field classifier | 1 correct on 153 eligible | 1 correct on 153 eligible |
| Expanded wording, agreement | 0 issued on 153 eligible | 0 issued on 153 eligible |

[Original evaluation](results/calendar.csv) · [Wording sensitivity](results/sensitivity.csv) · [Issued interval](results/intervals.csv). The original parser only recognizes “should state” with an LLM prefix. Applying a broader parser consistently recovered 32 additional numeric targets including the answered case, which uses “should mention.” The rubric files are unchanged. This is a local arithmetic check, separate from official answer judging.

## Fictional dispatch

Twenty reports were processed. The authored key excludes two relays from vehicle scoring. These are conditional matches to reference tracks.

| Policy | Correct at receipt | Wrong | Withheld | Correct later | Wrong | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Previous checked policy | 9 | 0 | 9 | 13 | 0 | 5 |
| Qualify each sentence | 8 | 0 | 10 | 13 | 0 | 5 |
| Also separate unreadable remainder | 9 | 0 | 9 | 13 | 0 | 5 |

[Report fields](results/report-fields.csv) · [Primary](results/dispatch.csv) · [Exploratory](results/tail/dispatch.csv). Report 6 preserved its plate prefix despite uncertainty about which car was moving. Report 17 lost a readable last character because the witness could not read the rest. Isolating that qualification recovered the match. At receipt nine cases were ambiguous and one lacked time under the primary policy. The exploratory version had eight ambiguous and one unknown. Later both had three ambiguous, one unknown and one disagreement with the search lead. Neither had an empty feasible set. Requiring a self-source claim reduced later matches to three.

## Next experiment

Classify the question's requested relationship before selecting its endpoints. Distinguish “When is the appointment?”, “When did I book it?” and “When did I attend?” Give each its own evidence requirement. Measure how many of the 13 mismatched plans become answerable while keeping unconfirmed attendance out of the occurrence history. Test new, independently labeled paraphrases before drawing conclusions about reliability.
