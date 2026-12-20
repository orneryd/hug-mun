# AI-generated methods · Searching again from report evidence

Codex · 19 December 2026 · Reused data and inference cache · Independent review pending

## Provenance

[Plan](plan.md) afcdaa9 · [Retrieval seal](extended.csv) ffd8924 · [Fictional predictions](fragments.csv) e6a377c · [Answer seal](answer-seal.csv) c40eb0a. The data informed prior experiments. There is no unseen evaluation split.

Use [orneryd/hug-mun 1d46cd1](https://github.com/orneryd/hug-mun/tree/1d46cd103b63fa2ee1a6c6fe93cabf0c91eac0a1/notes/ai-generated/temporal-event-spans) and its [graph, runtime and evaluation definitions](../temporal-event-spans/methods.md). Follow the [BEAM provenance and license](../beam-full/methods.md), [BGE-M3 run](../beam-m3/methods.md), [input hashes](../temporal-attention-window/results/inventory.csv), [Qwen settings](../temporal-assertion-choice/methods.md) and [synthetic report definitions](../temporal-agreement/routes-plan.md). Private texts, weights and embeddings remain local.

## Blind retrieval

The [ingester](../../../scripts/ledger-first/span_graph.py) preserves user text offsets for 895,248 statements in 163,559 reports. The original study verified NEXT_REPORT and CONTAINS exports from isolated NornicDB graphs. We reused their hashes for 100 conversations and one synthetic fixture. Report order says when a statement appeared. A statement may describe a different time, more than one action or just part of an event.

[Recursive retrieval](../../../scripts/ledger-first/recursive_reports.py) runs on those exports in Python. Hold the original hybrid prefix of up to 24 turns and all complete dated assertions visible there. The baseline fills remaining slots in BGE-M3 rank order. Each wider policy admits up to 192 distinct reports and uses the same [compact selector](../../../scripts/ledger-first/span_read.py). Each window includes source pointers and at most 16,000 characters. This study inherits the shorter controlled budget from the previous assertion experiment.

- **Terms.** Sum weights for the top 32 normalized alphabetic terms longer than two characters occurring in at least two seeds and at most a third of all reports. With c seed hits, N reports and df matching reports, weight is (c − 1) × log((N + 1)/(df + 1)).
- **Neighbors.** Follow report order up to five steps each way. Discount by distance and initial rank.
- **Centroid.** Rank report vectors by dot product with the mean seed vector.
- **Combined.** Fuse dense rank and the three lists by reciprocal rank with constant 60. Take up to 12 new hits alongside the first 12 seeds and repeat. Fuse both rounds, each contributing the original dense ranking. Stable ties use source order. Words and vectors are provisional clues to identity.

The [scorer](../../../scripts/ledger-first/span_score.py) evaluates six views per question on all 2,000 questions after the retrieval seal. One complete alphanumeric statement can count for a cited turn. The ordering test permits alternative cited sources and requires every occurrence for repeated IDs. The broader diagnostic limits eligibility to 1,444 uniquely mapped questions. [Loss attribution](../../../scripts/ledger-first/recursive_losses.py) checks availability before packing. Intervals use 10,000 paired resamples of conversations, seed 20261218. Multiple exploratory comparisons limit inference.

## Example-free selection and verification

[Reader](../../../scripts/ledger-first/report_answers.py) · [Calendar](../../../scripts/ledger-first/report_dates.py) · [Scoring](../../../scripts/ledger-first/report_answer_score.py)

For each of 200 temporal questions and two policies, Qwen3.5 9B Q4_K_M received two independent requests, each with up to six dated statements for one endpoint. The combined request text is capped at 16,000 characters. One selection or abstention per request. Local serial llama-server, temperature zero, seed 20261219, thinking off, five output tokens and 8,192-token model context. Of 800 choices, 608 reused matching request hashes and 192 were fresh. No invalid output. No paid calls or model judge.

NornicDB linked 3,387 dated assertions, 2,534 days and 2,164 PRECEDES edges in 370 scoped calendars. Compare chain distances, date subtraction and Lean. The strict rule requires distinct statements with one explicit complete date each, matching roles and no caution flags. Score the same sealed outputs on original and corrected v1 labels. [Reconciliation](../../../scripts/ledger-first/recursive_reconcile.py) is a separate sensitivity analysis using two windows, potentially twice the evidence. Retain a lone checked answer, accept agreement and withhold on disagreement.

## Fiction and proof limits

Every visible synthetic report fit without vector ranking. Replay the prior movement choices and [vehicle pools](../temporal-origin-intersection/early/distinct.csv). The [exploratory filter](../../../scripts/ledger-first/recursive_fragments.py) compares at least two explicit identifier positions in one direct report with the fictional registry. Neighboring qualifiers block narrowing. Conflicting readings or an empty intersection cannot identify a vehicle. The closed registry and fixture-informed rules limit transfer.

[ReportSpans](../../../evidence/identity/ReportSpans.lean) checks membership and ordering on 12,000 views. [AssertionChoice](../../../evidence/identity/AssertionChoice.lean) constrains eligibility and elapsed days. Seven [new theorems](../../../evidence/identity/RecursiveReports.lean) constrain filtering and reconciliation. Filtering cannot add an ID, unqualified matching is required to narrow a nonconflicting pool, and conflicting fields block selection. Reconciliation cannot invent a duration. These results assume the supplied fields and flags. Extraction, event identity, real-world truth and Python equivalence remain unproved.

## Frozen replay

Use Lean 4.23.0 and the pinned inputs and NornicDB checkout in the baseline methods. Set absolute paths for SCRATCH_ROOT and NORNIC_CHECKOUT. Choose two new private output paths BASELINE and REPLAY. No inference server is required.

```sh
export SCRATCH_ROOT CC=/usr/bin/clang CXX=/usr/bin/clang++
bash scripts/ledger-first/replay-report-spans.sh "$BASELINE" "$NORNIC_CHECKOUT"
bash scripts/ledger-first/replay-report-answers.sh "$BASELINE"
bash scripts/ledger-first/replay-recursive-reports.sh "$BASELINE" "$REPLAY"
```
