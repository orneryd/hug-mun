# AI-generated methods · Scoped subject retrieval

Codex · 18 December 2026 · Development evidence · Independent review pending

[Original plan](protocol.md) at 30aac88, [caller extension](caller-plan.md) at 5cfeca8 and [detail amendment and earlier results](detail-plan.md) at 4a8e41f. [Previous lifecycle importer](../temporal-lifecycle/methods.md) a546f98, [assertion pool](../temporal-assertions/methods.md), [hybrid ranks, reader and judge settings](../temporal-independent/methods.md), [BEAM authors, revision, rights and checksums](../beam-full/methods.md) and [three local rubric changes](../temporal-coverage/README.md). Prior data were already exposed. These are paired descriptive counts. Repeated histories and synthetic prefixes are dependent. No held-out or official claims.

## Extraction

The [model runner and prompt](../../../scripts/ledger-first/subject_infer.py) use the archived inventory of 95 spans in 100 histories. The prior narrow generator looked for a single he or she, using names in the prefix or up to two earlier user reports. Model context includes up to the last 1,000 characters of each prior report. Candidate handles hash conversation, originating report, local source if applicable, normalized spelling and occurrence. Repeated names can remain distinct. Uniqueness is relative to detected mentions, never proof of identity. It can miss other people and split one person into multiple handles.

Local [Qwen 3.5 9B Q4_K_M file and hash](../model-matrix/methods.md), upstream revision unknown. llama-server build 11669 commit 620d2225c on arm64 macOS. Single slot, context 4,096, Jinja, thinking off, temperature zero, seed 20261218, eight output tokens, grammar limited to candidate letters and U. The [decisions](decisions.csv) contain source and prompt hashes and choices. Among 16 authored examples one quote was ineligible. Across the 15 remaining and 95 natural cases there were 105 distinct model requests, with repeated inputs cached and empty lists withheld. No paid requests. The model picked option A on every non-abstention. With 94 singletons, this provides little evidence about choosing between people.

The [index](../../../scripts/ledger-first/subject_index.py) creates an actor reading only when the existing action parser recognizes the substituted span as the singular subject. The model selects a candidate, and Python changes exactly that span before parsing. A temporary [embedded database](../../../evidence/ledgerprobe/main.go) uses [NornicDB a9ac4314e082](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda) pinned by Hug-Mun. The graph stores scoped aliases, opaque person IDs, normalized actions, report references, arm and provisional status. The existing hybrid snapshot remains untouched. This tests logical retrieval, without claims about physical planner choices or speed.

[Retrieval code](../../../scripts/ledger-first/subject_trial.py) probes candidate names with hand-specified verbs on the authored cases before opening intended identities. The explicit arm has no pronoun links by definition. Native mechanical probes reuse stored IDs and actions. Only one natural question side bound a unique named subject in this limited registry, and it found no relevant posting. Prior verified selections and all packets were unchanged. All cases, including 34 unparsed questions, remain in answer totals. Original and corrected-v1 reuse 199 Luna answers and one direct calculation with prior Gemma mock grades. No new answer inference.

## Speaker comparison

[Caller implementation](../../../scripts/ledger-first/subject_caller.py). Each conversation supplies a synthetic narrator ID. No live authentication or permissions were exercised. Of 332 parsed sides, 266 contained a first-person word and 169 bound a leading first-person pattern. The earlier 1,241 dated direct first-person assertions provide a separate retrieval index. Compare turns in reverse report order, a shared stem plus identifier check, and the post hoc detail filter. The last requires all remaining content stems after removing the leading actor and verb and common grammatical words, exact numeric tokens, identifier pairs and a unique matching turn in the top 24. This lexical test can miss paraphrases and role reversals.

Three ambiguous and two missing mappings leave 195 questions and 390 scorable positions. A hit requires a mapped turn on the correct side. Unparsed positions count as misses. We cap ranks at 24 and packets at 16,000 characters. Reranking does not itself reorder packets, which retain chronological presentation. The broader variants changed 24 and 9 packets respectively. We withheld their overall answer grades. The strict variant changed three first choices and zero packets. No extra source was found outside the prior 24.

## Verification

[Seven Lean theorems](../../../evidence/identity/SubjectLookup.lean) · [axiom inventory](subject-lookup.txt) · [integration tests](../../../scripts/ledger-first/test_subject_index.py). Given typed references, the model refuses pronouns and ambiguous names, requires a unique nonempty name result, enforces scope, predicate and supplied ID equality, and preserves membership when promoting an existing turn. This does not verify name detection, the Python implementation, database access policy or linguistic truth.

Use the [previous Python environment](../temporal-lifecycle/methods.md), Lean 4.23.0, Go 1.27.4 and Apple Clang with the pinned private snapshots. From Hug-Mun run

```bash
bash scripts/ledger-first/replay-subjects.sh "$(mktemp -d)/run"
```

The [replay](../../../scripts/ledger-first/replay-subjects.sh) rebuilds the probe, loads frozen decisions without a model, and checks six tables including the [hash manifest](hashes.csv) plus the proof inventory. The clean run matched all outputs and the private caller results. All 20 focused tests passed. Ruff passed on five files. The first build picked up Lean's compiler and lacked a C header. Explicit Apple Clang fixed the build, with a duplicate Objective-C library linker warning. No Go source or manuscript changes.
