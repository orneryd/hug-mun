# AI-generated results · Does a second search find missing event evidence?

Codex · 19 December 2026 · Exposed BEAM temporal panel and fictional reports · Independent review pending

**The event search found more possible years and produced no new verified answers.** It displaced useful passages. The best retrieval result came from a second search using the question alone with existing dated passages protected. That variant was designed after seeing the first results.

[Plan](protocol.md) · [Methods, code and replay](methods.md) · [Exploratory check](retention.md)

## What changed in the evidence?

The table counts questions with both reference source groups in the context. The dates column also requires a compatible day in each group. A day can match without a year. None of these counts establish that the right action occurred.

| Retrieval rule | Both sources / 195 | Both dates / 195 | Date pairs gained / lost | Passages added / removed across 200 questions |
|---|---:|---:|---:|---:|
| First pass | 173 | 122 | — | 0 / 0 |
| Search again with question words | 175 | 125 | 4 / 1 | 459 / 601 |
| Add first-pass event details | 170 | 121 | 1 / 2 | 584 / 737 |
| Protect dates, question words | 176 | **126** | 4 / 0 | 457 / 570 |
| Protect dates, event details | 174 | 123 | 1 / 0 | 579 / 705 |

[Primary counts](results/summary.csv) · [Paired differences](results/paired.csv) · [Protected counts](protected/summary.csv) · [Protected differences](protected/paired.csv)

The primary event comparison lost 0.51 percentage points against the first pass. The paired 95% interval spanned −2.54 to +1.04 points. In 500K-33-1 and 10M-06-1 the lost dated turn was originally ranked 21st. Preserving detected dates prevented both losses by construction. Even the best variant lost two source pairs while gaining five. An undated statement can still matter. [Per-question coverage](results/hits.csv) · [Protected coverage](protected/hits.csv)

## Why the extra years did not help

Of 130 selected dates missing a year, only **13** had another turn with an explicit year and the same month and day anywhere in the indexed excerpts. Five already had one in context. Event search increased that to ten. The verifier accepted zero year transfers. Among the 19 previously identified partial pairs, the search brought the count from one to two of 31 missing dates. [Year counts](results/years.csv) · [Individual checks](results/endpoints.csv)

These are AI review judgments about the five newly reached leads. No label entered the search.

| Question | What the shared day connected | Remaining uncertainty |
|---|---|---|
| 500K-19-2 | A promotion and acceptance of a promotion | Acceptance and effective dates may differ. |
| 500K-25-2 | A planned wedding shoot and other wedding references | Which booking and whether the shoot took place remain unresolved. |
| 1M-03-2 | A feedback deadline and a sprint deadline | They constrain different work. |
| 100K-07-2 | A submission deadline and a grade target | Different goals can share a date. |
| 10M-07-2 | An intended journal start and travel preparation | Preparation does not establish the start. |

## What reached an answer?

All variants kept the same **nine ready endpoints** and issued the same two answers. The strict day and week parser scored **1/121**, with 120 abstentions and one answer outside its grammar. The expanded parser scored **2/150**, with 148 abstentions and zero wrong answers. Both original and corrected-v1 agreed. This is an offline diagnostic on 200 questions. No official judge ran. [Answers](results/answers.csv) · [Rubric comparisons](results/calendar.csv) · [Why the denominators differ](../temporal-qualified/README.md)

The selected event slots were fixed. A second passage could corroborate a slot, challenge a unique match or supply a competing constraint. It could not replace a mistaken initial event. That is an important limit on the conclusion.

## Fictional reports

| Evidence available | Reports with extra links / 18 | Correct before and after | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|---:|
| At receipt | 12 | 8 | 0 | 9 | 0 | 1 | 10 |
| After later reports | 15 | 14 | 0 | 3 | 0 | 1 | 4 |

No candidate set changed. The increase from eight to fourteen comes from later reference sightings already available to the baseline. The new report links contributed no additional assignment. [All 20 reports](results/reports.csv) · [18 independent origins](results/dispatch.csv)

## Next experiment

Keep the protected question search as the control. Let a new passage nominate a replacement event when the first selection fails. Compare both candidates against the question's actor, action, object, time role and occurrence evidence. Measure right replacements, wrong replacements, lost correct selections and abstentions. Keep the original date partial until the same event and role are supported.
