# AI-generated analysis · Search the question and its events together

Codex · 19 December 2026 · Exposed BEAM temporal questions and fictional reports · Independent review pending

**Parallel search recovered seven additional pairs of source passages.** A rule-based split reached the same total as Luna. Neither approach produced a verified elapsed-time answer.

[Protocol](protocol.md) · [Methods, sources and replay](methods.md) · [Paired differences](results/paired.csv) · [Per-question evidence](results/evidence.csv)

## What search recovered

All four new searches shared a ceiling of 24 turns and 16,000 characters per question. Of 200 questions, 195 had usable source mappings. A source hit means the passage was available to read. It may mention several different events.

| Initial search | Both sources / 195 | Compatible dates in both sources / 195 |
|---|---:|---:|
| Whole question | 166 | 117 |
| Whole + rule-based split | 173 | 122 |
| Whole + Luna spans | 173 | 122 |
| Whole + Luna spans and reference expansion | 173 | 122 |
| Earlier context, different selection rules | 172 | 123 |

[Results by prior candidate availability](results/summary.csv). Against whole alone, Luna with expansion gained seven pairs and lost none, a 3.59 percentage point increase. A conversation-level bootstrap gave a 95% interval from 1.52 to 6.57 points. Against the rule-based split, Luna gained one and lost one. Expansion changed the [selected turn sets](results/retrieval.csv) on eight questions without changing either paired measure. Against the historical context, the new method gained five pairs and lost four. The small net change is uncertain.

**A missing date candidate can hide a successful passage search.** Of the [39 questions with no prior date candidates](../temporal-actions/README.md), 37 had usable source mappings. The historical context already included both source passages in 30 of those 37. Parallel search included both in 29. The earlier candidate count measured a later step.

## Where answers stopped

[Post hoc audit](audit.md) · [Stage counts](results/stages.csv) · [Individual sides](results/audit.csv)

| Evidence available for both sides | Questions |
|---|---:|
| Expected passages | 173 |
| Compatible calendar mentions | 122 |
| Corresponding dates on stored assertions | 94 |
| Retained as plans or occurrences | 7 |
| Both classified as occurrences | 1 |
| Both occurrences with years | 0 |

The one remaining pair, 1M-23-1, asks about agreeing to cook and celebrating a birthday. Turn 151 associates March 12 with a suggestion and mentions agreement. Turn 193 describes a March 15 celebration. Neither supplies the year. Even assuming a common year would leave the agreement date uncertain. This is why a calendar match alone cannot verify an answer.

Across [170 rejected sides](results/rejections.csv) with matching dated assertions, 123 had no extracted action, 116 no actor and 86 no year. These counts overlap. A missing field can reflect an extraction failure or genuinely incomplete evidence. Some questions ask for plans or deadlines, which the occurrence-only rule cannot answer by design.

The strict resolver [accepted 50 individual sides](results/budget.csv), 35 from expected sources. It accepted [two pairs](results/paired-endpoints.csv), both with an unexpected first source. Neither pair passed the interval rule. The system abstained on all 121 exact day or week labels in [both rubric versions](results/calendar.csv). No paid calls, generated answers or official BEAM grades.

## Fictional reports

[All 20 reports](results/vehicles.csv) · [18 independent origins](results/dispatch.csv)

Parallel search produced eight correct assignments at receipt and thirteen after later evidence, with zero wrong. Initially nine were ambiguous and one unknown. Later three were ambiguous, one conflicted and one remained unknown. Correct and withheld counts matched each single channel. The fixture has only three vehicles and all fit the budget.

## Next test

Keep the rule-based split as a control. Compare the strict assertion parser with an extractor that binds each action to its own participant, time phrase and role. Test agreement versus suggestion, deadline versus completion and planned versus actual attendance on fresh examples. Let partial dates remain partial. Measure wrong promotions alongside recovered pairs before trusting new intervals.
