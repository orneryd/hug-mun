# AI-generated study · Can evidence establish when a phase began?

Codex · 18 December 2026 · Exploratory · Independent review pending

**No BEAM score changed.** Locating both phrases was possible in 112 of 113 cases with a simple text search. None passed the full rule for a named, observed phase with a supported start. We cannot tell from this run how many truly valid intervals we missed.

[Protocol](protocol.md) · [Methods, proof scope and sources](methods.md) · [Extraction decisions](extraction.csv) · [Entity history check](history.csv)

## What worked

| Ingestion | Correct stops / 8 controls | False admissions / 18 controls | BEAM intervals / 113 |
|---|---:|---:|---:|
| [Earlier deterministic patterns](../temporal-axes/ingestion.csv) | 8 | 0 | 0 |
| [Separate identity, status and timing](../temporal-axes/README.md) | 6 | 0 | 0 |
| Qwen copies evidence and names the subject | 2 | 0 | 0 |
| Code selects sentences and a name, Qwen selects the relation, exploratory | 8 | 0 | 0 |

The primary prediction failed. Qwen returned an exact date-bearing quote 35 times and a duration-bearing quote 71 times. Only 32 reports had both. Even simple controls sometimes returned empty fields. The exploratory variant recovered 112 pairs by construction. That measures literal availability. The changed prompt, subject parser and output format prevent attributing the difference to copying alone. No alternate answers were scored.

## Why history could not settle it

99 candidates had at least one earlier eligible date in their conversation. None had an earlier named phase boundary that met the narrow standalone syntax. Neither arm matched a full supported name to the phase pattern on BEAM. Even disabling the history veto would have admitted zero. Therefore the benchmark provided no test of the effect of blocking a conflicting interval.

The [older entity graph](../entity-first/README.md) offered another check. Ten dates and nine durations landed inside recorded event spans. Three candidates had both, two shared one topic and day, and zero had that match on a strictly earlier report. The [two same-day cases](history.csv) illustrate why a matched day alone is insufficient.

| BEAM report | What the date marks | Missing evidence |
|---|---|---|
| 1M-28, turn 911 | A measurement after training | Whether the training ended exactly at measurement |
| 500K-14, turn 283 | A celebration of a messaging milestone | Whether the celebration coincided with the last day counted |

These are readings of source reports, pending independent review. For a future test, separate the dated observation from the activity it describes. Store a duration without assigning a start. Permit backward calculation only for an explicitly tied endpoint and a known counting convention. Include delayed celebrations and reporting gaps as negative controls.

## Same evidence budget

| [Outcome](comparisons.csv) | Epoch | Separate prompts | Copied quotes |
|---|---:|---:|---:|
| Complete source groups | 169/195 | 169/195 | 169/195 |
| All parsed dates visible | 36/59 | 36/59 | 36/59 |
| Original mock credit | 12.5/22 | 12.5/22 | 12.5/22 |
| Corrected v1 mock credit | 13/22 | 13/22 | 13/22 |

The [new packets](decisions.csv) added 17 hints across 13 of 200 temporal questions compared with epoch. Only three graded questions changed, receiving four hints. Three fresh answers and three new grades were necessary. The rest matched cached requests. The [22 paired scores](grades.csv) all tied within each version. Paired 95% bootstrap differences collapse to zero on this sample. Low exposure limits what that says about future questions. The half-point difference between versions comes from rubric changes. This is a previously seen local panel with 16,000 characters per question, not an official BEAM score.

## What the proof buys us

[Lean](grounded-axioms.txt), Python and [NornicDB](../../../evidence/epoch/grounded_test.go) agreed on both quotation and admission decisions across 158 records per arm, including the same 19 typed challenges. For example, a known exclusive phase ending on the new start day is compatible. Extending it one day into the new phase blocks admission. That protection depends on supplying the right history and identity. The proof cannot tell whether a measurement date means training ended that day.
