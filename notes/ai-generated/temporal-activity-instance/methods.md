# AI-generated methods · Matching activities across messages

Codex · 20 December 2026 · Offline diagnostic · Independent review pending

Base [orneryd/hug-mun ac9bbad](https://github.com/orneryd/hug-mun/tree/ac9bbada964b41d1804fe19bca2d906804c1ff30/notes/ai-generated/temporal-elapsed). [Protocol](plan.md) ac0b02e, [prediction hashes](seal.csv) c6078f8. Exploratory [late-choice plan](alternatives-plan.md) 3423997 and [seal](late-seal.csv) fd6ebad. [Fixed scoring plan](control-plan.md) c89db75 and [seal](control-seal.csv) 8a292c2. The final ingestion audit is descriptive. All data were used previously.

## Inputs and reasoning

Follow the [BEAM snapshot and license](../beam-full/methods.md), [conversation hashes](../temporal-attention-window/results/inventory.csv), [graph, retrieval and runtime](../temporal-event-requery/methods.md), [date choices](../temporal-date-links/methods.md), [calendar assumptions](../temporal-elapsed/methods.md) and [fictional incident](../temporal-agreement/routes-plan.md). Both sets of 2,000 search windows were replayed. The comparison uses 200 temporal questions, user statements only, at most 16,000 characters per view. Two prompts together fit 16,000 characters per question per view. Reused the [example-free Qwen3.5 9B choices](../temporal-assertion-choice/methods.md) with Q4_K_M, temperature zero, seed 20261219, five output tokens per endpoint. No fresh embedding, inference, judge or paid calls.

Ali Rahbar, [My Mom Is Not Your Mom, v1, §§2.1–2.2](https://arxiv.org/pdf/2612.25673v1#page=2), describes why the same relational wording can have different referents over time. We tested the analogous risk for activities. Zian Zhao, Mingxing Mu and Lu Mi, [SeaMem, v1, Table D.11](https://arxiv.org/pdf/2612.13756v1#page=21), distinguish evidence delivery from reader performance. Here the evidence test checks source turns and dates, a different proxy. Both preprints accessed 20 December 2026.

## Policies and checks

[Scoring](../../../scripts/ledger-first/activity_instance.py) masks recognized dates, weights query terms by inverse frequency within the visible dated assertions and double weights terms specific to one endpoint. Add 0.16 per reader vote and 0.05 for passing role and caution checks. Sum both scores and add the smaller score to reward balanced coverage. Stable ties follow the existing shortlist order. Each assertion supplies at most one date per side using the prior local selector.

Instance ranking adds 0.45 for one shared typed key or two explicitly requested different keys. A same-kind mismatch vetoes a resolved binding. Multiple keys or caution cues leave the binding uncertain. Add 0.18 for each of at most two uncommon shared query stems after exclusions. Uncertain pairs get no bonus. The strict policy requires support. Neither policy merges records. Repeated actions under one key can still be confused.

[Database trial](../../../scripts/ledger-first/activity_instance_trial.py) computes features in Python and round-trips 10,306 ordered pairs through an isolated NornicDB graph. Each edge connects two date positions scoped to the question and search view. The slot resolves back to the original message and span in the frozen source bank. Cypher enforces scope and distinct handles on read. Each returned row must match the submitted values. A separate [calendar graph](../../../scripts/ledger-first/choice_chain.py) evaluated 299 unique inputs in 612 scenarios with 1,224 DATED links and 585 PRECEDES links under temporal.epoch. Checked each absolute gap against civil-day subtraction. Require eligibility and both years for checked outputs. Conditional outputs allow a unique gap under a 90-day assumption for missing years. Backed columns require additional identity support on the same winner. A column-name collision stopped the first export before scoring. Renamed the feature and added a regression test.

[Follow-up](../../../scripts/ledger-first/activity_instance_alternatives.py) scores each date by reciprocal assertion rank, 0.6 for the Qwen-selected assertion, whole-assertion query overlap fraction and up to 0.3 for relative local date score. The control filters the same ordered list to positions retained by the earlier local rule before taking two. This is a retrieval-only Python replay over graph exports. The old answer stays fixed even when cited evidence changes. The [numeric audit](delivered.csv) measures overlap with previous correct answers and cannot estimate a new reader’s accuracy.

[Evaluation](../../../scripts/ledger-first/activity_instance_score.py) checks seals before using reference data. Five questions lack unique mappings. Require two distinct positions with ordered source membership and matching month and day, and year agreement when both explicit. The [missing-pair audit](../../../scripts/ledger-first/activity_instance_missing.py) applies the same parser to the original messages, all graph assertions, the 192-message candidate pool and the packed window. Unreadable references remain misses. The expanded and narrow numeric labels use 150 and 121 questions. All paired intervals resample conversations 10,000 times, seed 20261218. Multiple exploratory comparisons, no multiplicity correction.

The 20 fictional reports use cached route candidate sets and assignment decisions. At receipt each report retains only evidence available on its arrival. At final review use the completed timeline. Descriptive overlap requires a shared color or body term, including uncertain mentions. Possible links require a nonempty candidate intersection. Unique links require equal nonzero singletons. Individual clocks and maneuvers were checked against the previous run. Pairs reuse observations in one invented incident, so there is no independent sample for population estimates.

## Lean and replay

[Ten Lean theorems](../../../evidence/identity/ActivityInstance.lean) cover distinct positions, classified conflict, strict support, eligibility, year and unique-gap requirements and subset relations. The [executable check](../../../evidence/identity/ActivityInstanceMain.lean) compared 20,992 link and 4,000 answer decisions. The inputs are flags supplied by Python. The proof does not verify their extraction, identity truth, ranking, database, late-choice algorithm or natural language answers.

Use Python 3.12.16 and Lean 4.23.0 on macOS arm64. Follow [prior instructions](../temporal-elapsed/methods.md) to build REPLAY, LINKS and WORLDS with the same database revision. Use absolute private paths. The [replay](../../../scripts/ledger-first/replay-activity-instance.sh) checks every published CSV. Keep raw texts and private graph exports outside Git.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-activity-instance.sh "$REPLAY" "$LINKS" "$WORLDS" "$NEW"
```
