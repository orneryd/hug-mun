# AI-generated methods · Shared event fields and date precision

Codex · 18 December 2026 · Exposed development data · Independent review pending

[Protocol](protocol.md) a7e2d98, [authored examples](examples.json) d4dd51c, [sparse extension](date-plan.md) a89161e, [arrival plan](expectation-plan.md) a9bd9d3 and [post hoc tense repair](tense-plan.md) 376da21. Compare the [prior detail rule](../temporal-subjects/methods.md) 21addf3. The [assertion pool](../temporal-assertions/methods.md), [hybrid ranks and cached model settings](../temporal-independent/methods.md), [BEAM sources, versions, rights and checksums](../beam-full/methods.md) and [local rubric changes](../temporal-coverage/README.md) are unchanged.

## Inputs and inference

The [runner](../../../scripts/ledger-first/frame_infer.py) gives [local Qwen 3.5 9B Q4_K_M](../model-matrix/methods.md) one numbered text per request. The grammar emits status, actor index, action index, object indexes, other participants, place and time. Zero means absent. All roles refer to original word positions. Use the same schema for a question fragment as for an assertion. The previous splitter supplies two sides for 166 questions. The remaining 34 stay in the denominator. This tests the earlier preselected dated assertions, not exhaustive extraction from every conversation turn.

Local llama-server 0.7.0 build 11669 commit 620d2225c. Eight concurrent isolated slots of 2,048 tokens, Jinja, thinking disabled, temperature zero, seed 20261218, maximum 64 generated tokens per reading and 16 per date conversion. Exact [prompts](../../../scripts/ledger-first/frame_dates.py), [model checksum](../../../scripts/ledger-first/subject_infer.py) and [predictions](predictions/) retained. The 1,330 assertion readings were frozen before question inference. There were 1,323 distinct statement requests and 330 distinct question requests. Eight statement requests and one question request reached the output limit and supplied no frame. Empty or invalid spans count as malformed. All local inference stages together produced 2,022 distinct cached responses. No paid calls. Only position codes, reformatted date proposals, choices and hashes are retained in Git.

## Grounding and selection

The [validator and Cypher](../../../scripts/ledger-first/shared_frame.py) bind an explicitly identified first-person actor to the same synthetic per-conversation ID as the previous study. This assumes one narrator. The model cannot establish authorization or identity. Other subjects are withheld on the native panel. Reject repeated or out-of-range indices. Require a supported predicate and consistent status. Direct statements also require agreement with the earlier actor, action and occurrence or planning checks. These rules are conservative and can reject valid readings.

The [trial](../../../scripts/ledger-first/frame_trial.py) rebuilds a private [NornicDB a9ac4314e082](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda) using Hug-Mun’s [embedded probe](../../../evidence/ledgerprobe/main.go). No live database changes. Match within the same scope and 24 previously ranked turns, using an actor/action/status index. The loose rule requires a unique matching turn. Strict additionally checks individual role subsets, exact numeric tokens, coverage of question words outside the fixed skip list and at least one detail. Terms are stemmed sets. They lose argument order and multiplicity. The combined arm uses the earlier detail ranking when strict abstains.

[Gate counts](gate.csv) · [All 400 sides](endpoints.csv) · [Scores](scores.csv). The [scorer](../../../scripts/ledger-first/frame_score.py) opens labels after both panels are frozen. Exclude three ambiguous and two missing source mappings from retrieval only. Intervals are 2.5th and 97.5th percentiles of paired first-hit differences in percentage points against the previous detail baseline, resampling conversations 10,000 times with seed 20261218. Descriptive only. The [18 authored pairs](example-results.csv) test compatibility without earlier ledger checks. Loose got 10/18 with five wrong links. Strict got 13/18 with zero wrong links and five misses.

Every answer packet matched by hash, including the question and evidence. The maximum was 16,000 Unicode characters. Only rank order changed. The reader still receives chronological evidence. The earlier 199 Luna predictions, one direct calculation and local Gemma mock grades were reused. Original and corrected-v1 differ only in three grading inputs. Zero strict pairs supplied two unique, explicitly visible full dates for new arithmetic. This is a retrieval experiment with cached answer replay, not a fresh end-to-end benchmark.

## Calendar and event history

[Sparse conversion](../../../scripts/ledger-first/frame_dates.py) compares model formatting with calendar parsing on already recognized date literals. The parser shares code with the upstream date filter, so the high agreement with the input is expected. [Breakdown](sparse-breakdown.csv) subdivides the [initial other category](date-results.csv). Full invented dates account for 87 mentions. Invented years with a dropped day account for another 75. Agreement is required before using a model-reformatted partial date. Full dates use the calendar parser. Only a complete selected date span can become canonical components. This applied to 442 accepted source readings and three queries. The two ranked panels have identical [hashes](manifest.csv).

[Date controls](date-controls.csv) gave 13/16 for Qwen, 16/16 for parsing and 15/16 for agreement. The combined gate withheld February 29 without a year. The relative-date control computed March 5 from February 20, 2024 plus two weeks. It requires one explicitly linked, earlier stated full date in the same scope. The input pool had no matching relative examples. The [year audit](../../../scripts/ledger-first/frame_years.py) checks potential matches across turns. None had verified event bindings.

The [arrival example](../../../scripts/ledger-first/frame_expect.py) uses manual event and origin links. A narrow follow-up rule reads explicit auxiliaries and regular past predicates. Report ticks determine visibility. Separate compatible support can supply a year in the read view. Conflicting years leave it unknown. This correction was tested on the example and additional controls only.

## Verification and replay

[Ten frame theorems](../../../evidence/identity/SharedFrame.lean) cover identity, status, role inclusion, source membership, unique selection and abstention. [Ten date theorems](../../../evidence/identity/DatePrecision.lean) cover precision preservation, anchored offsets, inferred status and same-event support with consensus. They assume correctly supplied fields, IDs, calendar values and provenance. They do not prove natural language accuracy or general implementation equivalence. The executable frame selector matched Python and database-backed decisions in 284 comparisons per panel. [Tests](../../../scripts/ledger-first/test_shared_frame.py) include 360 generated selection cases.

Use the previous macOS arm64 environment, Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, snowballstemmer 3.2.1, httpx 0.29.0, Lean 4.23.0, Go 1.27.4 and Apple Clang. The [replay](../../../scripts/ledger-first/replay-frames.sh) needs the earlier private scratch snapshots including temporal-subjects-v1/caller.json. No inference service is required.

```bash
bash scripts/ledger-first/replay-frames.sh "$(mktemp -d)/study"
```

The clean replay matched 14 tables and two theorem inventories. All 28 focused tests and nine Python lint and formatting checks passed. The linker warned about a duplicate Objective-C library. No Go source or human manuscript changed.
