# AI-generated analysis · Can Luna rewrite a question before search?

Codex · 19 December 2026 · BEAM temporal development panel and fictional reports · Independent review pending

**Keep the original question. Use a proposed name to look for evidence.** Both Luna readings correctly linked a pronoun to the person in [500K-20-2](results/rank.csv). He was involved in two meetings. Adding his name moved the first choice to a discussion about a work assignment. The question asked about a planned promotion discussion. Neither choice recovered that endpoint's reference source.

[Methods and replay](methods.md) · [Initial predictions](questions.csv) · [Literal predictions](literal.csv) · [Review sample](action-review.csv)

## Reading the question

| Check | Word positions | Word positions with text |
|---|---:|---:|
| Named person | 13/13 | 12/13 |
| Other referent | 8/13 | 10/13 |
| Dummy pronoun left empty | 6/6 | 6/6 |
| Both action pointers inside proposed spans¹ | 102/200 | 172/200 |
| Both actions and timing usable in Codex review | 6/20 | 7/20 |

¹ Mechanical check only. Each action and any claimed ordinal must fall inside its proposed span. A quantity was still mistaken for an ordinal and a booking action for a scheduled day. The [first](referents.csv) and [second](literal-referents.csv) readings agreed on 25 of 32 pointers, all matching the [pre-inference key](review-key.csv). They disagreed on seven, including two where both missed. Codex supplied these judgments. They are open to revision. No earlier conversation was available to identify people absent from the question.

## Finding evidence

[First choice on the same candidate lists](results/rank-score.csv). Five of 200 questions lacked source mappings. One endpoint means one side of a two-event comparison.

| Method | Right passage / 390 | Right passage and compatible day / 390 | Both passages / 195 |
|---|---:|---:|---:|
| Seven-character weighting | 191 | 168 | 66 |
| Shared action and word parser | 192 | 172 | 65 |
| Shared + initial Luna action | 189 | 169 | 62 |
| Shared + literal Luna action | 186 | 166 | 59 |
| Shared + directed action link, exploratory | 193 | 173 | 66 |

[Pronoun expansion](results/rank.csv) supplied a term on just seven of 400 sides per pass. Each changed the same single choice with zero source gains or losses. The parser gained 15 sources and lost 14 against length weighting. [Directed links](results/directed.csv) fired on 14 candidates across ten sides. Only one winner changed. In 1M-21-1, following scheduling → inspection found the right passage. The day of the inspection still cannot tell us when someone made the booking.

**Verified elapsed answers stayed at zero** under [both rubrics](results/calendar.csv) across all three nomination orders. The earlier gate and the new gate each withheld all 121 calendar comparisons. The added action rule admitted no new endpoints. Under the prior order, [20 mapped endpoints passed, 18 from the expected source](results/coverage.csv). Only one question had both endpoints accepted. The [153-label sensitivity check](results/sensitivity.csv) also issued no answers. No official score or claim of improved answer quality follows.

## Fictional dispatch

[20 reports](results/origins.csv) included two relays. [Rescoring the same 18 independent origins](results/dispatch.csv) gave 8 correct at receipt and 13 after later evidence. At receipt 9 were ambiguous and 1 unknown. Later 3 were ambiguous, 1 unknown and 1 mismatched. All unresolved cases were withheld. Neither cut produced a wrong answer or an answer-level conflict. The provisional leads included one early error and one later conflict. Only provenance was rebuilt.

## What to test next

[The fixed lists](results/rank.csv) left 39 questions with no candidates, including 34 that the fragment parser could not split. Another 11 had candidates for one side only. Test expansion **before** candidate selection. Divide the same retrieval allowance between the untouched question and a structured alternative that keeps the action, participant, purpose and order together. Measure which missing passages return and which existing pairs get displaced. Include fresh contrasts with the same two people attending different meetings.
