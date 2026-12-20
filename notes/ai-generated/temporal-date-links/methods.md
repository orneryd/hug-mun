# AI-generated methods · Source spans and temporal relations

Codex · 19 December 2026 · Reused conversations and model decisions · Independent review pending

Base [orneryd/hug-mun f2f3f5e](https://github.com/orneryd/hug-mun/tree/f2f3f5e0b18d9922fddc52107082f2f3790c9479/notes/ai-generated/temporal-identity-check). [Initial plan](plan.md) 632e437, [picks](seal.csv) and [distances](answer-seal.csv) 647ba83, results 8a4c7a4. [Exploratory plan](follow-up.md) 3180dc6, [picks](joint/seal.csv) and [distances](joint/answer-seal.csv) 091b71d. [Two-pair diagnostic](alternatives.md) e0526cd after reviewing both results. No new holdout, paid calls, training or model judge.

## Inputs and related work

Follow the [BEAM provenance and license](../beam-full/methods.md), [conversation and vector hashes](../temporal-attention-window/results/inventory.csv), [full source split](../temporal-event-spans/methods.md), [recursive retrieval and model settings](../temporal-event-requery/methods.md), [clock controls](../temporal-event-scope/methods.md) and [fictional vehicle definitions](../temporal-agreement/routes-plan.md). Rebuilt both searches using the previous BGE-M3 exports. Reused all 800 Qwen3.5 9B Q4_K_M choices with no examples, temperature zero, seed 20261219 and five tokens maximum. Each event had up to six options and could abstain. No fresh generation. The request text per question and each evidence view are separately capped at 16,000 characters.

Jiale Han et al., [RAG Meets Temporal Graphs, v1, p. 13](https://arxiv.org/pdf/2510.13590v1#page=13), illustrate temporal operators and granularity in a query extraction prompt. Their third example gives different years in input and output. This study keeps the literal source span and refuses to assign a missing year in the checked result. This is a separate implementation. [Paper inventory](../literature-20261219/catalog.csv), accessed 19 December 2026.

## Prediction

The [parser](../../../scripts/ledger-first/date_links.py) makes a second projection for multi-date statements. It cuts between date mentions using the first matching boundary, or the preceding date end when none is found. It retains source-relative offsets. A lexical rule marks occurrence candidates, schedules, deadlines, bounds and unresolved lists. Explicit ranges stay provisional. Negation, inherited uncertainty and missing positive cues may block promotion. These are heuristic regions. A date may still attach to the wrong action.

The [graph](../../../scripts/ledger-first/date_links_graph.py) gives each source a node key and checks the location of every time span within its action. It reads back the complete path and checks every field against ingestion. The original text stays in the separate, hashed source collection.

```cypher
MATCH (s:SourceSpan)-[:CONTAINS]->(a:ActionSpan)-[r:HAS_TIME]->(t:TimeSpan)
RETURN s.uid,a.seq,a.lo,a.hi,t.lo,t.hi,r.kind,r.phase,r.caution,s.scope,s.source,s.lo,s.hi
```

The [selector](../../../scripts/ledger-first/date_links_trial.py) reads the returned graph. Single-date statements retain the earlier decisions. With several dates, reward compatible roles by one, matching start or end by four and each distinct shared term by one. Contradictory phases and incompatible roles get zero. One positive winner is required. Bounds can supply provisional endpoints, never a checked occurrence. A disjoint choice can use the same statement twice only at different positions. Calendar differences use [NornicDB day epochs and PRECEDES](../../../scripts/ledger-first/choice_chain.py) through the [scenario walker](../../../scripts/ledger-first/event_year_trial.py), checked against direct subtraction. There were 614 initial and 561 exploratory calendar scenarios, including alternatives. An explicit result requires two years, a checked result also requires acceptable roles and caution flags. Conditional arithmetic assumes a common year when one is missing and tests ordinary and leap years when both are absent.

The [joint comparison](../../../scripts/ledger-first/date_links_joint.py) protects picks without multi-date statements. Elsewhere it vetoes competing nonempty statement choices. A unique common statement with different roles or opposite phases may take priority. Fiction uses the same graph layout for clock offsets and tests sentence-local caution while preserving report-wide relay and correction blocks. The [two-pair audit](../../../scripts/ledger-first/date_links_alternatives.py) deduplicates source and date handles before taking two. The priority arm uses the shared result of the first reader only when it actually selected one statement twice. Answers stay frozen.

## Evidence and proof limits

[Scoring](../../../scripts/ledger-first/date_links_score.py) checks both seals before reading labels. The 195 mapped cases exclude five without unique source mappings. Turn and month/day must match, with no explicit year disagreement. The available, shortlist and possible columns require distinct statements. Disjoint and shared scores additionally allow different links in one statement. The joint hits file flags these separately. The 150 and 121 numeric subsets use the same predictions on both rubric versions, with withheld answers counted as misses. Paired 95% intervals resample conversations 10,000 times, seed 20261218, without multiple-comparison adjustment.

[Twelve Lean theorems](../../../evidence/identity/DateLinks.lean) cover membership, positive score, strict dominance, ties, eligibility flags, distinct and present handles, protected decisions, disagreement, unique replacement and the two-candidate limit. [Executable checks](../../../evidence/identity/DateLinksMain.lean) cover 139 ambiguous decisions, 3,200 pair permissions, 1,600 exploratory choices and 1,200 alternative sets. They assume indexed inputs, supplied scores, compatibility, conflict and caution flags. The proof cannot establish language understanding, true event identity, a missing year or database correctness.

## Reproduction

Use the previous [runtime and private data setup](../temporal-assertion-choice/methods.md) on macOS arm64, Lean 4.23.0 and Python 3.12.16. Integrated NornicDB 5a7aa4515ecc3bbd43dce1528bb808593ad642ab passed the probe source comparison with [0c3099b93](https://github.com/orneryd/NornicDB/commit/0c3099b9378c886e12ce375a9bdc92cfdc366f1d). Use new absolute output paths. [Replay](../../../scripts/ledger-first/replay-date-links.sh) compares every study CSV, including the clock regression. The private snapshot, source texts and executable files are excluded.

```sh
export SCRATCH_ROOT CC=/usr/bin/clang CXX=/usr/bin/clang++
bash scripts/ledger-first/replay-report-spans.sh "$BASE" "$NORNIC_CHECKOUT"
bash scripts/ledger-first/replay-recursive-reports.sh "$BASE" "$REPLAY"
bash scripts/ledger-first/replay-date-links.sh "$REPLAY" "$NEW"
```
