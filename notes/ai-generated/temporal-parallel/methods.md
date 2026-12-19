# AI-generated methods · Two search channels under one context ceiling

Codex · 19 December 2026 · Retrospective diagnostics · Independent review pending

[Results](README.md) · [Protocol](protocol.md) 6aaa6c3 · [Frozen retrieval](results/frozen.csv) b45187c · [Audit plan](audit.md) 7cc2dd8

## Inputs

Local snapshots inspected 19 December 2026. Software references refer to orneryd/hug-mun 1026eb3. Rebuilt [linked actions](../temporal-actions/methods.md) 4c20a3b. Reused [BEAM and BEAM-10M splits, source versions, checksums and licenses](../beam-full/methods.md), [three corrected-v1 edits](../temporal-coverage/README.md), [BGE-M3 ranks and packet construction](../temporal-independent/methods.md), [hashes](../temporal-independent/hashes.csv), [Luna pointers](../temporal-actions/literal.csv), [field extraction](../../../scripts/ledger-first/fields_ingest.py), [fictional routes](../temporal-agreement/methods.md) and [specialist observations](../temporal-specialists/methods.md). BEAM annotations retain CC BY-SA 4.0. No real police records. No new model inference or payments.

## Selection

[Search](../../../scripts/ledger-first/parallel_search.py) reads each complete conversation without probing answers or citations. Recalculate BM25 over the original document text, up to 2,200 user and 240 reply characters. Check every whole-question lexical rank and reciprocal rank fusion with saved dense results against the pinned ranking. The structured branch runs independent lexical searches on the same corpus in a shared scan. Parallel describes independent candidate generation. This experiment does not measure concurrent execution or latency.

The deterministic control uses the previous [two-part parser](../../../scripts/ledger-first/endpoint_refs.py). The Luna projection uses each valid question span including its action and ordinal, plus the proposed actor if supplied. Expansion can add an earlier capitalized word or an alphabetic antecedent for it/its. These are search cues. Roles never enter verification from the model. The two endpoint rankings alternate, starting with A. The resulting list alternates with whole-question hybrid results, starting with the original. Keep the first appearance of a turn that fits. Stop at 24 turns, skipping any entry too large for the remaining 16,000 characters, including turn headers. Evidence is the first 1,000 characters of each user turn after suffix removal. The cap concerns delivered context. Search work, rank lists and actual lengths differ. The historical packet used different formatting and selection. [Budgets](results/budget.csv)

[Trial](../../../scripts/ledger-first/parallel_trial.py) uses the same [strict resolver](../../../scripts/ledger-first/independent_gate.py) on visible quotes for all four arms. This earlier deterministic assertion store covers every conversation, unlike the prior date-window pool. It is a different gate from the previous linked-action study. The 34 questions without deterministic fragments remain eligible for retrieval but have no interval decision. A fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) stores 137 distinct occurrence days across contexts under node keys and an epoch constraint, with 27 PRECEDES relationships. Check readback against adjacent visible dates in each context. A chain orders days. It establishes neither shared identity nor causation.

For fictional reports, the original search uses literal alphanumeric tag substrings against the available vehicle tags. Missing tag cues admit all. The structured search uses earlier Luna observations, positional tag compatibility and travel feasibility at each cut. Candidate order follows the fixture when matches tie. Keep all three available vehicle slots. Require a retrieved member of the full unique feasible set from [previous independent checks](../temporal-actions/results/routes.csv) with no explicit conflict. Shared prior checks use Luna-derived fields in every arm. This isolates initial retrieval. Exclude two relays from scoring.

## Assessment

[Scoring](../../../scripts/ledger-first/parallel_score.py) verifies the frozen hashes before reading labels. Each side needs a selected reference turn. This measures turn presence even if truncation removed the relevant clause. Date compatibility additionally requires a visible month and day matching the reference and equal years if both known. These checks do not establish which action owns the date. The 195 mapped questions and 121 strict day/week labels are different subsets. Replay identical predictions on each rubric. Paired percentile intervals resample conversations 10,000 times with seed 20261218. Prior exposure limits generalization.

[Diagnostic](../../../scripts/ledger-first/parallel_audit.py) uses reference groups after freezing to locate losses. One qualifying assertion suffices per side. A side can include both a plan and an occurrence. The additional [missing-field counts](../../../scripts/ledger-first/parallel_fields.py) cover 191 compatible assertions across 170 rejected sides. A field counts as absent only if missing on all such assertions for that side. The example in the report refers to BEAM 1M conversation 23, temporal question 1, turns 151 and 193 in the user-turn index. A suggestion and a commitment can have different times.

## Verification

[Eight Lean theorems](../../../evidence/identity/ParallelSearch.lean) cover channel membership, character and slot bounds, provenance, deduplication, first fitting original head, and the unique feasible identity requirement. [Axioms](parallel-search.txt). [Nine earlier endpoint theorems](../../../evidence/identity/Endpoints.lean) cover evidence flags, dated occurrences and path arithmetic. Python and Lean agreed on 1,400 BEAM merges, 120 report merges and 664 interval decisions. Proofs assume correct inputs, sizes, classifications and complete feasible sets. They do not certify natural language, NornicDB internals or historical truth. [Synthetic tests](../../../scripts/ledger-first/test_parallel_search.py) include a valid 14-day path, a plan, broken paths, duplicates, ambiguity and exhausted budgets.

Apple silicon macOS, Python 3.12.16, Lean 4.23.0, Go 1.27.4. With private snapshots under SCRATCH_ROOT run the [offline replay](../../../scripts/ledger-first/replay-parallel-search.sh) from the repository root.

```bash
bash scripts/ledger-first/replay-parallel-search.sh "$(mktemp -d)/study"
```

We rebuilt the linked-action dependency separately and supplied its absolute directory as argument two. The linker warned about duplicate -lobjc. The initial graph comparison used the database property name on the input record and failed. After correcting that readback check the replay matched 13 files. We then replayed the additional field audit separately and matched all 14 files together.
