# AI-generated study · Keep competing events before choosing a date

Codex · 18 December 2026 · Previously inspected data · Independent review pending

**Combining the search lists helped find evidence. Reserving space for rivals and adding warnings did not improve the answers.** Keep the combined pool as an experimental comparison. One questionable item accounts for the entire one-point net gain in local grading.

[Protocol](protocol.md) · [Methods, sources and proof limits](methods.md) · [Meter](usage.json)

## Which step helped?

| Cumulative policy | Both source groups / 195 | Correct ordered pair in first three / 195 | Original / 22 | Corrected / 22 |
|---|---:|---:|---:|---:|
| Hybrid plus linked reports | 169 | 77 | 12 | 12.5 |
| Include keyword and vector hits directly | 172 | 75 | 13 | 13.5 |
| Reserve space for competing assertions | 172 | 75 | 12.5 | 13 |
| Also flag alternatives to Luna | 172 | 75 | 11 | 11.5 |

[Search](search.csv) on 200 questions, five invalid citation mappings excluded. The combined pool gained four source matches and lost one (paired 95% interval −0.51 to +4.08 percentage points). It also let more distractors compete. First-choice ordered matches fell from 58 to 57. Date visibility stayed at 36/59. Reserving space kept both quotes for 184 of 184 proposed competitions, up from 175 in the pool and 142 at baseline. This measures availability of our own candidates. It did not increase source coverage. The primary prediction failed.

[Gemma grading](grades.csv) on the same 22 questions from 11 conversations with a 16,000-character evidence limit. Each change altered 15, six and 13 packets respectively. Zero-credit counts on the corrected view were nine, eight, nine and ten. The pool gained twice and lost once ([paired 95% interval](reader.csv) −9.09 to +18.18 percentage points). The gains included 100K-04-2, where Luna subtracted two exercise counts, and [1M-02-2](../temporal-quantities/README.md), where a four-day delay became an unsupported four-day interval. The latter answer also said the calendar dates were unknown. Removing this known ambiguous item as a sensitivity check leaves both baseline and pool at 12.5/21 corrected. The loss was 500K-02-1, where Luna dropped a conditional two-day estimate. A judge’s preference for a number does not validate it.

## What happened to the two plans?

In [500K-06-2](example.csv), held outside the 22, adding keyword hits moved the first candidate from turns 97 and 163 to the cited 97 and 575. [The competition detector](rivals.csv) flagged turns 575 and 159, another February 5 report. Turn 163 also remained in the packet. Despite seeing both plans, Luna gave four days in all variants. All earned zero. The April deadline lacked a year. A useful follow-up would be “Did you mean the five problems due February 5 or the six due April 1?”

A separate [post hoc rule](ambiguity.csv) would have withheld the earlier four-day interval and preserved the eight exact pairs from [the previous study](../temporal-neighbor/README.md). Only the inspected example reached its final comparison. No new correct interval was computed and the reader was not regraded under this rule.

On [15 designed probes](controls.csv) the rule agreed with 11 expected decisions. It missed written-out counts and deadlines expressed with “before”. It also asked unnecessarily when the question specified an actor or a month. [Lean](competing-axioms.txt) proves five properties of the typed check. The failures are in deciding which proposals should enter that check.

**Next test.** Keep the person, counted object, date precision and deadline relationship attached to each proposal. Apply the question’s explicit distinctions before ranking. Measure useful clarifications and unnecessary interruptions on independently labeled examples before changing the database.
