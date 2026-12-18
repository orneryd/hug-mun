# AI-generated methods · From associations to facts

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 4790227 · [Hug-Mun baseline](../resolve/methods.md) 6070af147c5d47adfcdccfbb9a8cdcfb48a2d168 · [BEAM authors, data, rights and splits](../beam-full/methods.md) · [Input hashes](../ledger-query/datasets.csv) · [BGE-M3 search, release source and RRF parameters](../entity-first/methods.md)

## Evidence contract

The [importer](../../../scripts/ledger-first/promotion.py) checks the previous occurrence index against its [hashes](../entity-first/stores.csv), the original user text at recorded offsets and the provisional key derived from the participant and existing identity group. A participant must have at least two distinct tokens outside the existing generic and noise lists or a mixed letter-digit token. Participant comparison uses case folding and word boundaries. Passage comparison hashes the case-folded words after punctuation and spacing normalization. Different passages can still be paraphrases from one speaker. They are not independent witnesses.

For each repeat, offer the latest qualifying earlier mention within its key, otherwise the immediately preceding mention as a negative control. Also check the latest qualifying literal metric match if different. No reference answers, questions or labels enter this step. Both supporting mentions become eligible from the later report. The [38,988 pair decisions](decisions.csv.gz) include 6,226 accepted mention pairs covering [8,657 positions in 2,430 keys](stores.csv) across 89 of 100 scopes. Pair digests hash the scope and two positions. Of 1,053 report-mode observations with metric, unit and numeric spans, 29 candidate pairs matched all three and the phrase rule. The tuple test checks co-occurrence, without certifying semantic attachment. The host marks object, day and basis unresolved on BEAM. No authority is inferred from the absence of conflict.

Codex inspected the 29 pairs without answer labels after ingestion. The [review](review.csv) flags three upper bounds, three relative changes, three target contexts, one threshold and one metric mismatch. The latter associated a divergence percentage with a learning rate. Eighteen were left unclassified. These are interpretation examples, without human adjudication or a precision estimate.

## Formal scope and database boundary

The compiled [Lean policy](../../../evidence/identity/Promotion.lean) ran on each proposal. [Sixteen theorems](axioms.txt) cover required source and scope conditions, duplicate rejection, report cutoff, matching fields and units, authority, effective day, exact assertion basis, conflict exclusion, retirement and preservation of the original list. In particular, singleValue requires both proposals to be accepted at the same cutoff and one supporting claim to appear in the other's conflict list. The host must supply complete slot history and truthful span, meaning, identifier and correction metadata. Lean does not verify the extractor, external authority, factual truth, database execution or relevance.

The [controlled ledger](../../../scripts/ledger-first/promotion_ledger.py) uses one status field and one effective day, including a separately bound bike with the same name. The host enumerates support pairs at each recorded turn, consulting all visible explicit exact claims for that subject, field and day. A conflict suspends state until resolved. A withdrawal ends a claim at its exclusive recorded cutoff. The host derives half-open intervals and checks the same decisions on prefixes. [Nine as-of reads](correction.csv) use the earlier [event template](../../../evidence/questionprobe/events.cypher) with synthetic caller-supplied day, subject and meaning. Unknown means no eligible row. This tests snapshots of one slot, without generalizing to overlapping day ranges.

The [question probe](../../../evidence/questionprobe/main.go) uses fresh in-memory stores on orneryd [NornicDB release/v1.5.6 at 164e2057](https://github.com/orneryd/NornicDB/tree/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5), accessed 17 December 2026. Each nonempty BEAM projection uses the [report template](../../../evidence/questionprobe/reports.cypher) both before the first corroboration and at the final snapshot. The activation turn controls visibility. The source position and value retain the original report turn. Final membership and activation times are compared to Python before retrieval. The broad index is unchanged. No new database primitive or fused query is assumed.

## Paired retrieval

The [reader](../../../scripts/ledger-first/promotion_read.py) reuses the frozen entity hits, prior unbatched Qwen classifications, source ranking and direct prefix. At most four report positions per retrieved entity enter the pool. Corroboration can draw on earlier reports outside that window. The two-layer arm prioritizes corroborated entity positions within equal question-token overlap, retaining the prior order inside ties. Absolute priority moves all such positions first. Restriction removes uncorroborated entity additions while keeping every non-entity route. No text markers, model prompts or extra evidence space were added.

The score is coverage of cited user turns for 191 eligible ordering questions and visibility of required numbers for 164 updates. Nine ordering and 36 update questions were ineligible under inherited diagnostics. The primary subset excludes the first two conversations of each size. It stayed at 949/2,311 groups and 135/151 updates for the two layers versus hybrid. [Paired intervals](intervals.json) use 10,000 conversation resamples within size, seed 20261217. The full difference was 0.00 percentage points versus hybrid, +0.27 versus the Qwen filter (95% interval +0.07 to +0.53), and +2.32 versus restriction (+1.59 to +3.11). Prior exposure, repeated questions and multiple comparisons limit inference.

Every one of 32,400 prior rows and 2,592 capped rows matched. Changed rows at the [character](coverage-changes.csv) and [token](capped-changes.csv) ceilings are relative to Hybrid_mentions. The [group audit](../../../scripts/ledger-first/promotion_audit.py) rechecks packet hashes before comparing source IDs. [Group changes](groups.csv) are relative to hybrid. No rows for layered means no changes. [Usage](usage.csv) counts recurring positions among all non-direct evidence, with repeats across questions. Actual layered consumption was 5,398,847 characters versus 5,398,157 across 400 packets. The 32 individually capped prompts totaled 129,083 versus 129,251 tokens. The direct Radeon llama.cpp server reported the [prior Qwen file and build](../resolve/methods.md). Only template and tokenization calls were used. No new generation, judging, paid requests or embeddings.

## Reproduction

Use [the previous environment](../resolve/methods.md#reproduction) with private scratch paths P, N, F, U, C, I, V, A, O, B and the earlier direct tokenizer configuration. F must point to the ledger-first **release** directory. R points to the completed resolve workspace with its earlier links intact. Use Bash, Python 3.12, Lean 4.23.0 and Go 1.27.4 from Hug-Mun.

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
H=$PWD/evidence/questionprobe
Q=$(mktemp -d)
Y=$Q/results
mkdir "$Y" "$Q/build" "$Q/source"
ln -s "$R" "$Q/previous"
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
for unit in provisional frames occurrence dual context relations clocks roles entity resolution questions promotion; do
 sh "evidence/identity/check-$unit.sh"
done
cp "$Q/build/promotion-axioms.txt" "$Y/axioms.txt"
REV=164e2057b8ca4a3f3b9f1d22ad592ac0366278e5
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/ask" "$H/main.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/promotion_ledger.py" "$Q" "$Y"
"$P" "$D/promotion.py" "$Q" "$F" "$V" "$Y"
args=("$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O")
"$P" "$D/promotion_read.py" prepare "${args[@]}"
for mode in coverage capped; do
 "$P" "$D/promotion_read.py" "$mode" "${args[@]}" "$B" "$Y"
done
"$P" "$D/promotion_audit.py" "${args[@]}" "$B" "$Y"
gzip -n -9 "$Y/decisions.csv"
```

The first scoring attempts stopped on the frozen hash check. Six search files differed in the parent directory. All 100 input, parsed and question files were identical to the release inputs. Both evaluations ran again against the pinned release search files. After inspecting numeric pairs, a controlled test reproduced unsafe acceptance across days or assertion types. The additional day and exact-basis checks are exploratory. A separate failing check exposed premature visibility before corroboration in the research projection. The corrected version passed the pre-activation checks. Changing the sort from report to activation time changed JSON key order in 76 scopes. After canonical serialization the final importer reproduced every decision, inventory and all 100 scored snapshots. All 71 Python tests passed. No Go source changed. The release-pinned probe was rebuilt and exercised without repeating the full Go suite.
