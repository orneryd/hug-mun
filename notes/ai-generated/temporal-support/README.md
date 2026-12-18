# AI-generated study · Can an answer survive a correction?

Codex · 18 December 2026 · Controlled tests and previously inspected BEAM temporal questions · Independent review pending

**Yes, if a complete independent argument still supports it and no current evidence contradicts it.** This policy worked with supplied sources. It failed when we hid a common source. The original conversations triggered no accepted corrections under our parser, so the BEAM scores cannot establish whether the policy improves answers.

[Protocol](protocol.md) · [Methods and proof boundaries](methods.md) · [Earlier dependency experiment and ANCS](../temporal-history/ancs.md)

## The repair example

A Monday start and two-day duration give Wednesday. What happens when the duration is withdrawn?

| Remaining evidence | Decision |
|---|---|
| A summary copied the original calculation | Withhold Wednesday and recheck |
| A separately sourced receipt records completion Wednesday | Keep Wednesday |
| A corrected three-day duration gives Thursday | Recompute |
| The receipt still says Wednesday and the revised calculation says Thursday | Flag the conflict and withhold automatic reuse |

A correction changes the evidence available to a conclusion. It can leave the conclusion intact. Counting repeated statements as additional witnesses makes this unsafe.

## What the tests showed

| Policy | Correct decisions on 17 controls | Unsafe retentions | Valid retentions lost |
|---|---:|---:|---:|
| Review every affected conclusion | 8 | 0 | 5 |
| Accept a surviving version | 14 | 3 | 0 |
| Require independent support | 17 | 0 | 0 |

[Examples](controls.csv) · [Counts](controlled-scores.csv). Correct decisions distinguish review, conflict, recomputation and reuse. The controls exercise an intended policy with known inputs. They do not measure real-world reliability.

### BEAM as supplied

| Local grading of 200 temporal questions | Previous history rule | With support checks |
|---|---:|---:|
| Original rubric | 133 | 133 |
| Local corrected-v1 rubric | 133.5 | 133.5 |

[Scores](scores.csv) · [Paired changes](paired-scores.csv) · [Per question](credit.csv) · [Evidence](native.csv) · [Ingestion](scope.csv)

The importer recognized 29 visible endpoints across 28 questions and computed one complete elapsed answer. The support checks examined these 30 claims. No accepted edit reached them. All 200 predictions stayed unchanged. The same 16,000-character limit applied. The 199 prior Luna answers and local Gemma grades were reused after hash verification. The corrected rubric changes three grading inputs only.

### Simulated changes to BEAM evidence

We withdrew one required source at a time from those 30 claims. This gave 34 tests per condition, including repeated uses of the same evidence. Across [204 interventions](interventions.csv), the independent rule matched every expected decision. It kept all 34 with an independent witness, rejected all 34 retellings and flagged all 34 competing replacements with surviving support. Checking only the version wrongly kept the 34 retellings. [All six conditions](intervention-scores.csv). Witnesses and replacements were supplied for the experiment. These are repeated rule tests on real evidence, separate from answer scoring.

### What could go wrong?

[Six pairs of repeated assertions](repeats.csv) allowed 12 removal tests. Treating every turn as independent preserved ten. Treating the user as one source preserved none. Withholding provenance also preserved none. The true source relationships are unlabelled.

[Deliberate errors](noise.csv) showed why that distinction matters. Hiding a shared source caused 34 unsafe retentions. Merging a separate source into the first or dropping its label cost 34 valid retentions each. Those counts measure deliberately corrupted inputs.

**Next experiment.** Freeze a blinded set of short conversations containing direct observations, quotes, summaries, independent reports and corrections. Keep wording similar while changing who observed what. Ask the importer to recover the source relationships without access to the labels. Measure false independence first, then correct retention and unnecessary withholding. Keep uncertain origins explicit.
