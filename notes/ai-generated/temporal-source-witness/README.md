# AI-generated study · Can exact source pointers establish a duration?

Codex · 19 December 2026 · Local Qwen3.5 9B · Exploratory on reused conversations · Independent review pending

**The strict rule answered zero of 150 duration questions.** It failed the [planned test](plan.md). Even ideal word choices could have passed only three questions under these rules and fixed retrieval. The model was also sensitive to a formatting example. Both problems belong in Hug-Mun. This run gives no reason to change the database or the official score.

## What happened

We asked Qwen to identify a word, date and time role in each cited passage. We computed the number of days only when both dates survived. All 200 temporal questions had the previous 16,000-character, 24-turn retrieval setting. We measured exact days on the 150 with numeric targets. These local checks are separate from the full BEAM suite.

| Input or rule | Original right / wrong / withheld | Corrected v1 right / wrong / withheld |
| --- | ---: | ---: |
| Earlier timeline reader | 27 / 23 / 100 | 28 / 22 / 100 |
| Earlier reader with source text | 50 / 47 / 53 | 51 / 46 / 53 |
| Subtract complete dates | 20 / 31 / 99 | 21 / 30 / 99 |
| Require word and date pointers | 1 / 0 / 149 | 1 / 0 / 149 |
| Also check local wording and time role | 0 / 0 / 150 | 0 / 0 / 150 |

The lone pointer answer matched the selected reference events. One side failed the stricter role check and the other failed the clause boundary check. On the 121 stricter numeric labels neither pointer rule answered any question in either view. Zero answers leave accuracy among attempts undefined. [Scores](scores.csv) · [Paired intervals](paired.csv) · [Individual outcomes](outcomes.csv)

## Two separate problems

**1. The example influenced the output.** The prompt showed a completed first event and a missing second event. In the [200 responses](pointers.csv), Qwen returned that exact example 81 times. It withheld the second event 182 times and the first only twice. All outputs followed the required format.

In a [follow-up](diagnostic-plan.md) on the same first 20 questions we changed just the example word number, then removed the example. The passage content stayed fixed.

| Example | Returned O4/1 U | Returned O7/1 U | Second event withheld |
| --- | ---: | ---: | ---: |
| Word four | 8 | 0 | 16 |
| Word seven | 1 | 9 | 19 |
| No example | 0 | 0 | 2 |

The output followed the example. We have not established whether those extra second-event pointers are correct or whether the effect holds across all 200. [Counts](copies.csv) · [New calls](examples.csv)

**2. Even a perfect pointer chooser would have few options.** Of 150 original numeric questions, 51 already had two complete candidate dates. We enumerated all word and role choices at each matching date. Only three pairs could pass the strict checks. All three date differences matched both numeric rubrics. Only two also matched both annotated event sources and days. This is a diagnostic limit, not three model successes. [Possible pairs](bound.csv) · [Ceiling](ceiling.csv)

Across all 400 slots, the first stopping reasons included 22 missing candidates, 173 model abstentions on present candidates, 63 invalid positions, five different dates and 73 missing years. Of 64 remaining slots, 23 failed the boundary check, 24 had qualifying language, ten disagreed on role, four failed lexical overlap and three passed, all on the first side. [Decisions](answers.csv)

## Fictional reports

At both cutoffs the pointer identified three of four movements with zero false positives and 17 abstentions across 20 reports. The additional literal check changed none. Qwen missed “went over the line” in [fictional report r10](../temporal-agreement/reports.csv). The earlier deterministic extractor recovered all four without false positives. Neither relay passed. Single-report inputs were reused at final review. [Control counts](controls.csv) · [Predictions](reports.csv)

The [unchanged vehicle resolver](../temporal-attention-window/results/vehicles.csv) on 18 direct reports gave five correct assignments at receipt and ten later. Ambiguities fell from eleven to six, unknowns stayed at two and abstentions fell from thirteen to eight. No wrong assignments or conflicts.

## What to try next

Keep the original text. Let code enumerate candidate clauses around each date and give the model one event at a time. Ask it to choose a clause or decline, without a sample answer. Preserve the quoted text and offsets. Separate missing years from action mismatch so a later independent mention can supply the year. Measure whether a correct clause is even available before testing the reader. Keep wrong-actor, shared-date and deadline examples as negative controls.

[Methods, Lean scope and reproduction](methods.md) · [Prior comparison](../temporal-source-links/README.md)
