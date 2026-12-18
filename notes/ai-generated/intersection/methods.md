# AI-generated methods · Parallel retrieval and verification

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 21abd65 · [Design](design.md) · [Baseline](../implicit-time/methods.md) eb9c7ed · [BEAM authors, splits, source and license](../beam-full/methods.md) · [Input hashes](../implicit-time/inputs.csv) · [BGE-M3 cache](../beam-m3/methods.md) · [NornicDB retrieval](../entity-first/methods.md) · [Earlier relations](../relations/methods.md) · [Time roles](../date-roles/methods.md)

## What ran

Use the previous four prompts per conversation across all 100 conversations. The harness reads the saved [filtered hybrid lookup](../../../evidence/chainprobe/entity.cypher) from each scope and previously materialized NornicDB paths. These are cached, final-snapshot inputs. A later report can affect an earlier identity assignment. There is no new database build or sequence of live Cypher calls. Each feedback round runs a new in-memory search over the original parsed observations. Retrieval work is higher than in the baseline. No latency claim.

The [proposal request](../../../scripts/ledger-first/intersection_hints.py) passes the question and up to three distinct excerpts drawn from the ranked entity report trails. For each selected entity use the first available distinct user substring, up to 180 characters from an observation offset. No task category, scoring source IDs, answers or rubrics enter this prompt. One direct local llama.cpp request per question, serial, no T3 or Bifrost. The endpoint reported Qwen4-35B-A3B-GSQ-RCO-Q2_K_XL-00001-of-00002.gguf and b13145-efa8709c5. No independent weight hash. Temperature 0, seed 20261217, thinking disabled, 48 tokens maximum. Grammar limits output to two lowercase English-style words for each branch. The two suggestions share a prompt and can be correlated. Neither is a premise for verification.

All 400 proposals ended normally. Private vote files bind the model, input and parameters by digest. The [public query audit](queries.csv) retains input and proposal hashes only. No Qwen generation in subsequent rounds. No new embeddings, answer generation, grading or paid calls.

## Search and feedback

[Baseline A](../../../scripts/ledger-first/intersection_replay.py) restores the previous direct and hybrid candidate lists, frozen BGE-M3 turn scores and a 0.20 in-range bonus for the 21 explicitly dated prompts. Match all original packet measurements, including SHA-256, against dense for 379 prompts and range for 21. Document embeddings can include the beginning of a following assistant reply. Only user clauses appear in the packets.

The [two workers](../../../scripts/ledger-first/intersection_loop.py) share read-only indexes. Each search starts from A's scores. Give 0.04 for branch language in the turn, 0.10 for an adjacent path position and up to 0.10 and 0.08 respectively for matched fractions of original suggestion and feedback terms. The time branch follows 51 same-turn PRECEDES links, eight previously admitted PRECEDES links from unbatched date classification, and report trails for the retrieved entities. The explanation branch follows 42 CAUSED and 49 RESULTED_IN links. Graph hops are bidirectional for discovery. Lexical indicators such as “after” and “because” also activate candidates. A hit is neither a causal inference nor evidence that a change occurred.

Each worker keeps its first 24 ranked turns with parsed observations. Select a representative clause within each by adjacency, branch cue, term hits, question overlap and original order, in that priority. The first three tests can activate a clause. From the first eight active clauses, extract up to four terms outside the question and initial suggestion. A term must appear in at least two turns and at most the larger of two and one third of turns rounded down. Rank by count, then lower document frequency and lexical order. Double the contribution from reports active on both paths in the coupled version. The next query also follows one graph hop from each representative plus the initial entity trail heads.

Stop when the ordered pair of ranked turn lists, representative positions, activation and link flags repeats, or after four rounds. Use the last state even on a cycle. A fixed point describes search behavior, without implying the answer is correct or complete. The independent and coupled versions start from the same first round. Two threads execute each round with a barrier before feedback. The independent run supplies B and C, with a common stop for the pair.

Combine lists by reciprocal rank with constant 60. A same-position active match earns an extra 1/61. Verification earns a further 1.0. Single-branch and fused lists fall back to A's order outside the shortlists. Keep up to 72 direct positions, offer up to 24 further turns and fill from prior candidates. To hold extraction fixed, the [packer](../../../scripts/ledger-first/semantic_time.py) picks a clause by original question overlap. It may pick a different clause from the one used in feedback. The reranker therefore cannot guarantee the agreed clause reaches a reader. Reordering a common shortlist also need not change any selected text.

## What was proved

[Lean source](../../../evidence/identity/Intersection.lean) · [Proof inventory](axioms.txt) · [Executable adapter](../../../evidence/identity/IntersectionMain.lean) · [Controls](fixtures.csv)

Compiled Lean receives a proposed pair when both paths activate the same turn. Intersection requires equal, nonempty scope and event keys. In BEAM the key is the clause position within that conversation. It does not resolve distinct descriptions of a real event. Verification additionally requires matching nonempty subject and claim, a strictly earlier cause time, an explicit attribution, both attestations current at the knowledge cutoff, distinct nonempty sources and roots, affirmative independence, complete conflict review and no live opposing assertion. Replacement takes effect at its recorded turn. Strictly earlier is a modeling choice for this test and excludes simultaneous effects. The rule does not model an intervention.

The host must provide trustworthy bindings, the time and causal interpretation, correct source lineage and a complete set of relevant contradictions. Lean checks implications of those inputs. It does not prove the natural-language classifications, extraction, graph completeness, statistical independence or real-world truth. On BEAM the two paths point back to one observation. No separate trusted registry exists. Leave unresolved fields empty, both attestations false and conflict review incomplete. This makes zero verifications a designed safety outcome. E retains D's provisional evidence. It cannot measure a verification accuracy gain on this dataset.

[Constructed cases](../../../scripts/ledger-first/test_intersection.py) provide known inputs to the same compiled rule, including trusted supporting records, conflicting versions, shared sources, reversed time and incorrect identity. Check each after one and 100 rounds with changing access counts. Additional tests cover a two-hop discovery, fixed points, cycles, bounds, feedback and ranking.

## Evaluation and reproduction

[Ceiling](ceiling.csv) uses 16,000 characters. [Matched](matched.csv) also caps each packet at A's actual length for that question. Whole clauses may leave unused space. [Intervals](intervals.json) use paired conversation resampling within size, 10,000 draws, seed 20261217, percentile 95% intervals in percentage points. The primary subset excludes the first two conversations per size. [Previous scoring and exclusions](../implicit-time/methods.md) apply. Nine ordering and 36 update questions are excluded from their respective scores. A hit means a cited turn was present. A complete update includes the required numeric literals from cited source turns. Neither establishes an answer or correct causal interpretation. All comparisons are exploratory and unadjusted.

The [audit](../../../scripts/ledger-first/intersection_audit.py) independently recounts packet differences, outcomes and stopping reasons. The [diagnostic](../../../scripts/ledger-first/intersection_limit.py) uses only the unresolved searches. It checks the first four state hashes against the frozen run, then tests repetition through round 16. No new score is computed. A state includes ordered report indexes, positions and activation and adjacency flags, sufficient for the next transition given the fixed corpus and prompt.

Run from Hug-Mun with the [previous private inputs](../implicit-time/methods.md#reproduction), Python 3.12.16 and [Lean 4.23.0](../ledger-identity/methods.md). Q points to the earlier semantics workspace. R is the date-roles workspace and H the entity-first workspace. M contains the BGE-M3 cache. F is the ledger-first release directory. Only the initial hint step needs the direct pinned model through the earlier private LEDGER_READER_PORT and LEDGER_READER_KEY_FILE configuration. For an offline replay populate Z/votes from the preserved private cache and omit that one command. Do not publish prompts, passages, votes, endpoints or keys. The public hashes alone cannot reconstruct private inputs.

```bash
set -eu
umask 077
Z=$(mktemp -d)
Y=$Z/results
D=$PWD/scripts/ledger-first
export LEAN_PATH=$Z/build PYTHONPATH=$D VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir "$Z/build" "$Z/votes" "$Y"
sh evidence/identity/check-intersection.sh
cp "$Z/build/intersection-axioms.txt" "$Y/axioms.txt"
"$P" -m unittest discover -s "$D" -p test_intersection.py -v
"$P" "$D/intersection_hints.py" "$Z" "$F" "$H"
"$P" "$D/intersection_replay.py" "$Z" "$F" "$Q" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$M" "$R" "$Y"
"$P" "$D/intersection_audit.py" "$Y"
"$P" "$D/intersection_limit.py" "$Z" "$F" "$B" "$M" "$R" "$H" "$Y"
"$P" scripts/verify.py --source "$N"
```

The extension adds an optional round limit with default four. The scored run used that same four-round transition. The 216 extended cases exactly reproduced the initial four states. The six focused test cases exercise compiled policy and search controls. This study does not requalify the database or rerun every earlier study.
