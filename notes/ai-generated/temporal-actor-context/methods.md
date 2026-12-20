# AI-generated methods · Context and source selection

Codex · 20 December 2026 · Exploratory development data · Independent review pending

## Sources and inputs

Kun Xu, Han Wu, Linfeng Song, Haisong Zhang, Linqi Song and Dong Yu, [Conversational Semantic Role Labeling](https://arxiv.org/pdf/2104.04947#page=3), arXiv 2104.04947v1, pp. 1, 3–4, accessed 20 December 2026. Their speaker indicators and history motivated separating the two sources of context. This English heuristic does not reproduce their Chinese dialogue model. Two private library searches yielded no further evidence used in this study.

The [baseline](https://github.com/orneryd/hug-mun/tree/8bffc01c7a1ac936c6251ca623bee1e731362847/notes/ai-generated/temporal-role-match) records the software, [datasets, licenses and hashes](../beam-full/methods.md), [parser](../temporal-role-match/methods.md), [prior inference and judging](../temporal-joint-assignment/methods.md), [fictional constraints](../temporal-agreement/routes-plan.md) and [evidence packets](../temporal-selective-open/methods.md). We rebuilt the report graphs, temporal windows and evidence packets in isolation. Cached BGE-M3 ranks, Luna answers, Gemma event comparisons and the previous 527,934-text parse were reused. [Example-free Qwen selection](../temporal-timeline-axes/README.md) was an earlier experiment. No new generative inference, model judge or paid call. The two widths are alternatives. No packet got extra text. Two passes of at most 16,000 characters each are not 32,000 tokens.

## Procedure

Use [Hug-Mun 32d7119](https://github.com/orneryd/hug-mun/tree/32d711915d9526da0a4ec632fc2f9ec67869ed26/scripts/ledger-first). The [primary run](../../../scripts/ledger-first/actor_context_run.py) checks the original ranks for every question and routed line. It uses [projection](../../../scripts/ledger-first/role_match_graph.py) in isolated NornicDB databases with epoch constraints. Two report cutoffs check 149,637 projected action frames across 100 conversations. The query returns shared actions. Context comes from the same visible packet. The exploratory pass uses those cached parses locally and asserts identical baseline and explicit-actor decisions. Fictional retrieval rebuilds feasible paths and checks pair agreement in NornicDB at every cutoff for each pass.

[Transfer](../../../scripts/ledger-first/actor_context.py) allows one distinct actor and a single predicate with a missing actor in a fragment starting with an English word ending in “ed” or “ing”. It blocks selected pronouns, coordination, quoted speech and other risk cues. The question precedes the draft by construction. A source can use at most two visible earlier excerpts in its own message. These are not necessarily consecutive in the original transcript. The user is assumed stable in a BEAM conversation. Independent reports have separate speakers. Explicit actors can be common nouns. Matching an actor with a compatible shared action earns 0.5 once. No permanent identity follows.

[Perspective](../../../scripts/ledger-first/actor_context_subject.py) reparses drafts with spaCy 3.8.7 and en_core_web_sm 3.8.0 without NER. It tests second-person active subjects, excluding detected quotes and coordinated subjects. A draft can address someone else. The [wording alternatives](../../../scripts/ledger-first/actor_context_extra.py) follow the [exploratory protocol](follow-up.md). Adjacent pairs use normalized content words after filtering. The protected arm can move the combined score’s first choice ahead only if that exact turn and excerpt already occur among the original three. Addresses are distinct. Only question-level search has no sibling events, so the discount does nothing there.

## Evaluation

[Primary](seal.csv), [exploratory](exploratory-seal.csv) and [post-score](protected-seal.csv) predictions were hashed before their respective evaluations. Prior results were known. [Scoring](../../../scripts/ledger-first/actor_context_score.py) verifies original and corrected v1 questions, the three rubric edits outside ordering, 200 unchanged ordering rubrics, and earlier baseline counts. The previous matcher assigned 621 of 1,536 expected events. The same-line measure restricts to 310 assignments on 108 questions with 783 expected events. Secondary pooled counts let evidence move across lines. The per-question denominator includes unmatched expected events. Paired conversation resampling uses 10,000 draws with seed 20261218. [Matched inputs](matched.csv) join [perspective diagnostics](shifts.csv) by key and line. [Original intervals](paired.csv) and [exploratory intervals](extra-paired.csv) are descriptive and unadjusted. One fictional scenario supplies no independent trials.

[Eight Lean theorems](../../../evidence/identity/ActorContext.lean) characterize the proposal gate and show a protected promotion preserves the multiset and ignores an outside candidate. The [runtime check](../../../evidence/identity/ActorContextMain.lean) compares transfer decisions against Lean. Python checks address equality after sorting before scoring. The proofs assume accurate input flags and address encoding. They cannot establish correct subjects, chronology, completeness of histories or answer quality.

## Replay

Python 3.12.16 on macOS arm64, Lean 4.23.0 and integrated NornicDB 5a7aa4515ecc3bbd43dce1528bb808593ad642ab. Follow the [previous prerequisites](../temporal-role-match/methods.md) including the pinned offline parser and verified role cache. Use new absolute output paths.

```sh
export SCRATCH_ROOT NLP_PYTHON
bash scripts/ledger-first/replay-actor-context.sh "$BASE" "$AXES" "$PACKETS" "$WINDOWS" "$ROLE" "$NEW"
```

No case was dropped for a runtime failure. The initial Lean permutation lemma needed its symmetry direction corrected. The baseline bonus and scoring routines were rerun after factoring them for reuse. The regenerated prior tables matched.

The clean replay reproduced all published CSV outputs. It passed 31 tests and compared 246,850 transfer decisions with Lean. The count includes repeated observations across questions and widths.
