# AI-generated methods · AttentionIndex

Codex · 19 December 2026 · Research prototype · Independent review pending

## Scope and chronology

[Original plan](protocol.md) a56a518, [adaptation](adaptation.md) dc2793a, [native comparison](native-plan.md) 2be58e7, [protected choice](gate-plan.md) 5726538 and [speaker sensitivity](speaker-plan.md) 53a7c6d. The last three are exploratory, each informed by earlier results. Public history retains the prediction checksums at 6cdccde, f622172, 8ced390 and 97e3e85. Private fitted parameters were removed before publication. The commits preserve study order, without proving blinding.

See the [BEAM distribution, hashes and CC BY-SA 4.0 annotation terms](../beam-full/methods.md), [corrected-v1 changes](../temporal-coverage/README.md), [previous panel and vector protocol](../temporal-activity-action/methods.md), [vector manifest](../temporal-activity-action/results/vector-seal.csv) and [fictional routes](../temporal-agreement/routes-plan.md). Reused the original questions, archived Luna field extractions and 2,102 cached 1,024-dimensional BGE-M3 vectors. The prerequisite replay rebuilt upstream decisions and compared its output to the archive. A later run reused that checked build. No new model generation, embedding request, paid call or official judging.

## Implementation and sources

Primary passages checked 19 December 2026.

- Preston Rasmussen et al., [Zep, v1, PDF p. 5, §§3.1–3.2](https://arxiv.org/pdf/2501.13956v1#page=5). Separates candidate search and reranking. The methods here use a different evidence representation.
- G. V. Cormack, C. L. A. Clarke and S. Büttcher, [Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods, SIGIR 2009, §1](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf). Sum 1/(60 + rank) over available rankings. The four-channel pilot allows partial lists and tied ranks.
- Ashish Vaswani et al., [Attention Is All You Need, v7, §3.2.1, equation 1](https://arxiv.org/pdf/1706.03762v7#page=4). The score here uses a softmax over three field similarities. A learned scalar per field replaces learned query and key matrices. No token-level transformer was trained.
- Ali Rahbar, [My Mom Is Not Your Mom, v1, Table 1](https://arxiv.org/pdf/2612.25673v1#page=3). The [speaker check](speaker-plan.md) tests an assumed user within one conversation. The speaker key remains unavailable for the fictional reports.

The [synthetic generator](../../../scripts/ledger-first/dial_train.py) drew 1,024 nine-choice histories with seed 20261219, trained for 250 steps and evaluated all nine choices on 512 new simulations, seed 20261220. The top choices were correct 230 times for RRF, 234 for linear and 237 for attention. The simulation includes noisy agreement on event fields and uses surrogate ranking channels. Its accuracy cannot be compared numerically to BEAM.

The [source-only fit](../../../scripts/ledger-first/dial_adapt.py) sorted 2,414 distinct source windows by content key. Of these, 919 lacked any usable vector and 36 had only one. For the remaining 1,459, seed 20261221 selects a populated field to mask and eight distractors from the other active windows. All questions, fictional examples and reference labels are excluded from optimization. Earlier retrieval selected the inventory of source windows. This is transductive matching on a known corpus. It sees no new evidence text at query time.

The [embedded host](../../../evidence/ledgerprobe/main.go) registers the built-in [Heimdall subsystem](../../../evidence/attention/index.go) through [RegisterStartedPlugin](https://github.com/orneryd/NornicDB/blob/6cacad7d26c8d1a49dd6a00b966c58be6383f14a/pkg/heimdall/plugin.go#L899-L905). It injects a single namespaced engine and subscribes to [storage create notifications](https://github.com/orneryd/NornicDB/blob/6cacad7d26c8d1a49dd6a00b966c58be6383f14a/pkg/storage/event_subscription.go#L12-L32). In this path the plugin needs no general event dispatcher or background database credentials. These tests ran in fresh isolated databases. They give no multi-user access-control assurance.

A source node carries a local ordinal. A directed INDEX_SUPPORT link binds the vector-bearing action to that source. Missing links, conflicting IDs and mismatched ordinals fail the import. The callback copies input and records link endpoints. The host closes the input set and supplies the random draws. The [Go trainer](../../../evidence/attention/train.go) computes similarities, gradients and 100 updates of the seven gate parameters. All 19 coefficients, including 12 fixed ones, matched the NumPy control at ten decimal places. The fitted values are bound by the host for Cypher and exported privately for native replay. The final ranker uses a frozen snapshot.

## Two paths through the same context

The [Cypher trial](../../../scripts/ledger-first/dial_trial.py) stores a separate candidate graph including role, conditional status, time fields, a protected selection flag and raw source turns for audit. It reads back 2,775 passages after scoring. It only uses the archived fields for ranking. The [function plugin](../../../evidence/dials/main.go) runs in-process. These are the query operations for the first side, simplified to show the scores.

```cypher
MATCH (m:DialAction {scope:$scope})-[:SUPPORTED_BY]->(s:DialSource)
RETURN m.uid, s.turn, apoc.hugmun.channels($first,m.frame)
```

The [client](../../../scripts/ledger-first/dial_rank.py) assigns ranks for pooled vectors, aligned fields, fixed source-side attention and a one-item incumbent list. The next query computes the scores.

```cypher
UNWIND $candidates AS r
RETURN r.uid, apoc.hugmun.dials(r.sim,r.ranks,r.signals,$adapted)
```

The client keeps the best five RRF positions including boundary ties. A tied best score within 1e-9 yields no choice. Independent NumPy evaluation checked [5,610 field comparisons and 3,270 rank rows](results/checks.csv). Source retrieval and the final verifier retain the incumbent even if a ranker disagrees.

The [native branch experiment](../../../scripts/ledger-first/native-attention.patch) runs a fresh in-memory search service per nonempty request, with result caching disabled. [SetReranker](https://github.com/orneryd/NornicDB/blob/6cacad7d26c8d1a49dd6a00b966c58be6383f14a/pkg/search/search.go#L7426-L7487) installs an opt-in second stage. The [host](../../../scripts/ledger-first/dial_native.py) supplies pooled vectors, text and field cosines. The plugin gate combines them with temporal role, prior choice and native fusion scaled by 61/2. The provider computes the final score at query time, preserving native order for ties. Each replay checks candidate identities, exact first-stage order, valid permutations and numeric agreement. Of 400 endpoint requests, 359 produced lists, 35 lacked a query and six lacked documents. Missing requests count as no selection. This scoped service uses existing windows. It does not search the entire BEAM corpus again. For motion, the report supplies the query and the three labels are documents. A missing movement phrase skips search.

## Verification limits

The [Lean theorems](../../../evidence/identity/DialGateMain.lean) prove that a nonzero incumbent survives, a new choice requires a matching action, participant and compatible fields, and review requires a direct claim and a complete-date flag. They take these booleans as assumptions. The [gate implementation](../../../scripts/ledger-first/dial_gate.py) compared 1,600 BEAM decisions and 80 negative controls with Lean. The controls explicitly lack a named person and a dated action. They do not measure automatic identity recognition. [Scoring](../../../scripts/ledger-first/dial_score.py) uses the same annotated source and compatible date checks as the prior study. Missing years can be compatible in retrieval. Review separately requires year and day. The paired percentile intervals resample conversations 10,000 times with seed 20261218. No multiplicity correction or independent test corpus.

## Reproduction

macOS arm64, Go 1.27.4 with system Clang, Python 3.12.16, NumPy 2.5.5 and Lean 4.23.0. The initial probe used [the pinned dependency](../../../evidence/go.mod) a9ac4314e. A second build used the integrated research worktree based on 6cacad7d2. The four-channel rankings and counts were identical. The saved patch contains the native experiment source and tests only. Its SHA-256 is 262840ca5e172fcfc1ad7e9ff6ce1568f689b7ac8647cc99f3b7185db56b447c. No changes to production search are required.

With the [previous private inputs](../temporal-activity-action/methods.md), a clean matching NornicDB checkout and dependencies available, run from the repository root.

```sh
export CC=/usr/bin/clang CXX=/usr/bin/clang++ GOMAXPROCS=2
bash scripts/ledger-first/replay-dials.sh "$NEW_DIRECTORY" "$FIELD_CACHE" "$NORNIC_CHECKOUT"
```

An optional fourth argument reuses a checked activity-action build. The script checks the private fitted models by hash, compiles a matched native plugin and host and compares the public tables byte for byte. The first standalone replay skipped a patch inside a nested checkout. Limiting Git discovery to the fresh scratch directory corrected that issue. Source text, private caches, binaries, fitted coefficients and the human manuscript remain outside the study.
