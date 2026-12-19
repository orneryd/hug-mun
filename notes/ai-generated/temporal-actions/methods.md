# AI-generated methods · Question pointers and linked actions

Codex · 19 December 2026 · Exposed development cases · Independent review pending

[Findings](README.md) · [Protocol](protocol.md) 92a70d5 · [Refinement](refinement.md) a236a50 · [Retrieval plan](retrieval.md) 83a7c9b · [Directed comparison](directed.md) 4331b9a

## Data and inference

Checked local inputs 19 December 2026. Rebuilt orneryd/hug-mun 9a386c2 [action dates](../temporal-action-dates/README.md) and its [nominal controls](../temporal-nominals/methods.md). Reuse their [BEAM and BEAM-10M versions, splits, licenses and hashes](../beam-full/methods.md), [corrected-v1 rubric](../temporal-coverage/README.md), [saved nominations](../temporal-specialists/methods.md) and [fictional route test](../temporal-agreement/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No real police data. Software below refers to orneryd/hug-mun 539c1db.

[Question requests](../../../scripts/ledger-first/whole_question.py) used gpt-6-luna, strict JSON, one original temporal question per call, default service, reasoning effort none, no seed, maximum 360 output tokens. First request checked before up to six concurrent calls. Each answer points into that question. Zero denotes missing or unresolved. No conversation, answer, evaluator or source positions supplied. [Initial meter](usage.json) and [combined meter](cumulative.json) recorded 400 successful requests in 400 attempts, 399,404 input and 28,349 output tokens, estimated USD 0.0641 of 2. No paid judging. Pass two jointly changed prompt and choice encoding. Input costs differ. No causal attribution to either change alone.

[Audit](../../../scripts/ledger-first/question_audit.py) checks input and request hashes, bounds and referent keys for 32 pronouns in 29 questions. Compare exact word positions, allowing alternatives as a limitation. A dummy pronoun has target zero. The sample takes every tenth sorted question starting with the first. Codex reviewed actions and roles together after seeing both readings, before retrieval. No human adjudication. A clean span can still misidentify the action. The [private viewer](../../../scripts/ledger-first/question_review.py) joins both readings and these judgments. Public files omit raw questions and private responses.

## Candidate search and answers

The [trial](../../../scripts/ledger-first/linked_trial.py) uses the same 2,533 masked windows, up to 29 local tokens within 129, 2,628 candidate appearances and 16,000-character selector ceiling. No new passages or selector calls. Retain the original text. For the prior order only, rescore each list by old term weights or stem overlap plus one vote each for matching action kind and order. This changes several features together. Ties follow candidate order. All zero scores yield no selection. Only 332 of 400 sides had fragments, 311 had candidates.

An optional vote matches one in-span Luna head within a uniquely aligned fragment. A separate vote matches an earlier antecedent outside the fragment, restricted to an activity noun for it/its or a capitalized token otherwise. Capitalization does not prove personhood. Proposed actors and timing roles were reviewed but never applied as constraints. The directed variant adds one vote to the common parser when two distinct action kinds occur in the same order as a traversed link. [Ranking](results/rank.csv) was frozen before reference joins, then held fixed in the exploratory extension. [Scoring](../../../scripts/ledger-first/linked_score.py) checks the [manifest](results/frozen.csv), expected turn and compatible month/day, requiring equal years where both are known. Correlated endpoints, prior exposure and tiny changes preclude superiority claims.

[Ingestion](../../../scripts/ledger-first/linked_actions.py) wrote [2,031 action mentions](results/actions.csv) with local keys from masked record and word position. [91 provisional ABOUT edges](results/edges.csv) connect an action to a task in the same window. In 85 the target alone had a provisional date pointer. In six neither did. Only 13 mentions in the whole graph met the separate direct syntax check. The grammar is narrow, first-person and English. Order can describe the whole clause. Keys distinguish mentions within this snapshot. They cannot unify repeated reports. Read back nodes and edges at zero and final turn in fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) with node key, epoch constraint and scope/kind index. The graph uses report turns for visibility. No throughput measurement.

Frozen answer nominations run separately from ranking. Preserve prior selections. Add only a unique eligible candidate matching the nominated lead at a missing-role gate. Require direct dated evidence, matching scope, role, order if requested, compatible action and first-person cue. [Lean](../../../evidence/identity/LinkedAction.lean) proves eight conditional properties of eligibility and selection, including date ownership, ambiguity and preservation. [Axiom report](linked-action.txt) · [Tests](../../../scripts/ledger-first/test_linked_actions.py). Python and Lean agreed on 6,375 checks and 1,200 picks. This assumes truthful flags. It cannot validate parsing, temporal truth or the entire database implementation.

For the synthetic control, link each report to a sighting and each explicit relay to its earlier report. Check origin readback at every receipt. Only after all 40 origin comparisons agreed did we reuse vehicle choices and rescore at both cuts. This tests provenance, with no new vehicle inference.

## Offline replay

On Apple silicon macOS, Python 3.12.16, Lean 4.23.0 and Go 1.27.4, run the [replay](../../../scripts/ledger-first/replay-linked-actions.sh) with the previous private snapshots available under SCRATCH_ROOT.

```bash
bash scripts/ledger-first/replay-linked-actions.sh "$(mktemp -d)/study"
```

We rebuilt the previous study first and passed its directory as the optional second argument. The linker warned about duplicate -lobjc. All 15 result files matched byte for byte. The private replay directory also contains review.html and review.csv. Publishing the pointer data permits inspection without republishing conversations. Full replay requires access to the pinned inputs.
