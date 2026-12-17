# AI-generated study · Does remembering the last action help?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Yes for finding cited turns. Answer quality with that history is still untested.** Keeping discussion separate from reported actions recovered 25 cited groups. Looking up the previous action during ingestion recovered another 10. One of those ten repeated the same source.

[Vertical ingestion diagram](flow.html) · [Methods, data and checks](methods.md) · [Prior experiment](../occurrence/README.md) · [Lean proofs](../../../evidence/identity/Dual.lean)

## What improved?

| Evidence given the same search and character budget | Primary ordering groups | All eligible ordering groups | Updates with required numbers |
|---|---:|---:|---:|
| Previous occurrence model | 846/2,311 | 912/2,590 | 143/164 |
| Add discussion timeline | 869 | 937 | 143 |
| Also allow shortlisted neighbors | 869 | 937 | 144 |
| Instead require lexical support and admission | 869 | 937 | 144 |
| Instead require Qwen and admission | 869 | 937 | 143 |
| Discussion plus latest earlier action | 879 | 947 | 143 |
| Restrict that lookup to cue-bearing clauses | 869 | 937 | 143 |
| Earlier action plus adjacent clauses | 879 | 947 | 143 |

[400 questions](coverage.csv) · [Paired estimates](summary.json). Primary gains were 1.00 percentage point for discussion over the previous model (95% bootstrap interval 0.63–1.41) and another 0.43 points for looking back (0.16–0.78). These are previously studied conversations. The [new release](methods.md#release-comparison) reproduced the graph digests, paths, packets and score tables across all 100 conversations with search and model outputs frozen.

**The reader gained one update answer.** On [32 local questions](dual/mock.json), Qwen with Gemma grading rose from 13.5 to 14.5 points. Updates rose from 10.5 to 11.5/16. Ordering stayed at 3/16. One win, 31 ties, no losses. The paired interval includes zero. [Inferred links](linked/mock.json) changed none of those 32 prompts. The history and supporting-clause rows are retrieval tests only.

## Where the apparent gains came from

* **Ingestion.** A fragment described being stuck. Its next clause supplied the actual task of summing an arithmetic sequence. A sales question recovered quantity, price and date from the preceding clause. Neighboring context changed 333/400 packets with no change to eligible coverage scores. [Inspect all ten gains](context.csv).
* **Scoring.** Eight questions contained repeated source sets. Collapsing identical alternatives within each question changed the denominator from 2,590 to 2,576. [Unique counts](unique.csv) were 907 previous, 932 dual and 941 with history. The extra ten became nine. One quote can cover multiple distinct groups too. The original metric measures turn coverage, even for irrelevant fragments.
* **Inference.** Of [5,938 candidates](stores.csv), Qwen inspected 699, proposed 319 links and [passed admission on 86](proposals.csv). In a [small inspection](review.csv), only three of eight admitted suggestions clearly fit, four mismatched and one was unclear. One rejected vote looked supported. These are machine judgments. Same-turn links mainly add detail within a turn already found. They changed 25/400 packets without improving coverage.
* **Batching.** On [24 synthetic controls](controlled.csv), raw Qwen matched 7, Qwen plus rules 9 and rules alone 22. In a [post hoc check](format-plan.md), one pair per call matched [20 with letters and 17 with words](format.csv). This motivates a separate test on unseen examples. No BEAM retuning followed.

**Next test.** Keep the action, its object and supporting clause together at ingestion. Evaluate whether a reader can identify the specific event, and how often two similar objects get confused. Compare single-pair inference with and without the prior action. Require separate evidence before any trusted state update.
