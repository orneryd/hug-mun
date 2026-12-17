# AI-generated methods · Building and reading a temporal chain

Codex · 17 December 2026 · Local exploratory study · Independent review pending

[Primary protocol](protocol.md) · [Additional comparison](cross-plan.md) · [Source data, rights and checksums](../beam-full/methods.md) · [Earlier pilot and parsing](../ledger-first/methods.md) · [Prior hybrid and models](../ledger-clauses/methods.md)

## Two kinds of time

The [ingester](../../../scripts/ledger-first/chain_ingest.py) reuses the deterministic spaCy records and exact user text from the [release manifest](../ledger-query/datasets.csv). It validates source offsets and quotes, then seals a fresh [embedded graph](../../../evidence/chainprobe/main.go) per conversation. There is no question, task, label, reference or search rank in the import. Keys are unique inside one store. Observation keys combine turn and Unicode character offset.

| Link | Direction | Meaning |
|---|---|---|
| SUPPORTED_BY, PART_OF | Observation → Clause → Message | Where the statement came from |
| NEXT | Clause → Clause | Next parsed span in this message |
| NEXT_REPORT | Message → Message | Next user report, even across assistant turns |
| NEXT_MENTION | Observation → Observation | Next occurrence of this normalized target in report order |
| PRECEDES | Slot → Slot | Next effective change on one subject and field |
| VERSION, ASSERTED_IN | Slot → Claim → Observation | A recorded version and its source |
| SUPERSEDES | Claim → Claim | Explicit correction of the preceding version of this slot |

The first four rows apply to BEAM. Case folding and alphanumeric splitting normalize the extracted target, ignoring empty and pronoun-only targets from a [fixed list](../../../scripts/ledger-first/chain_ingest.py). Mentions can occur within one message. Different objects can share a name. The reader follows NEXT and NEXT_MENTION in both directions. NEXT_REPORT records provenance order and is tested separately.

The final three rows require [explicit structured changes](../../../evidence/chainprobe/timeline.go). We tested these with [synthetic input](../../../evidence/chainprobe/bike.jsonl) and [expected reads](history.jsonl). The supplied subject, field, value, effective time, recording time and correction target are trusted inputs. Source links are checked structurally. No semantic verifier certifies the quote. Ordinary nodes carry identities so existing relationships can connect changes, versions and evidence.

One slot per effective start. A revision must identify the immediately preceding version at that start and arrive strictly later. The batch sorts effective starts and recording times separately, derives half-open ends, then installs node keys, a subject index and two temporal.epoch constraints. An invalid batch discards its private store. The [single state query](../../../evidence/chainprobe/state.cypher) takes the latest applicable start among claims visible by the knowledge cutoff. A late report can close an effective interval in hindsight. Using that final end date when reading earlier knowledge would hide the original answer. This prototype covers replacement histories with persistent state and no expiry gaps. It does not implement concurrent incremental updates or automatic promotion of prose to facts.

[Tests](../../../evidence/chainprobe/main_test.go) cover synthetic history, distinct fields and subjects, stored links, overlapping writes, stale revisions, span boundaries and batches. A negative test initially admitted omitted or null times as epoch zero. The importer now rejects all four cases while allowing explicit zero.

## Matched reading

We kept [NornicDB e50767a95](../ledger-query/methods.md) fixed and used its [in-memory Badger engine](https://github.com/orneryd/NornicDB/blob/e50767a95f96db85a4536309974d0d62d243c6d6/pkg/storage/memory.go#L31-L77). After loading, replay the original top 96 positions per question. Use [ReadAdjacentEdges](https://github.com/orneryd/NornicDB/blob/e50767a95f96db85a4536309974d0d62d243c6d6/pkg/storage/namespaced.go#L404-L406) with [AdjacentBoth](https://github.com/orneryd/NornicDB/blob/e50767a95f96db85a4536309974d0d62d243c6d6/pkg/storage/adjacent_edge_read.go#L6-L22). Verify counts against expected lengths and returned paths against independently built adjacency. The [store manifest](stores.csv) hashes the imported payload and returned paths. The application packs quotes from these reads. This experiment holds search fixed. No new embeddings, inference during ingestion, engine modifications or implicit plugins.

The [reader](../../../scripts/ledger-first/chain_read.py) starts with the same direct quotes in every condition. Within each group, rank by question-word overlap, then a number or change cue, then source position. Add whole quotes by priority prefix. Stop at the first group that cannot fit in full. Render in report order, with a gap marker between non-neighboring spans. A direct hit in the prior compact tuple format can be longer when rendered as a quote.

- **Direct** uses only matched clauses.
- **Nearby** adds immediate clauses first, then immediate mentions. Only one of 32 prompts had room for the latter.
- **Across** is a [post hoc isolation test](../../../scripts/ledger-first/chain_cross.py). Use only immediate mention neighbors from other reports. Retain the same disjoint groups. Of 1,395 distinct eligible additions summed across questions, 91 also belonged to the adjacency group and were excluded. No skipping over intervening mentions.
- **Hybrid** reuses the [previous local results](../ledger-clauses/mock.csv). It differs in both search and rendering. Direct is the primary control for the effect of following links.

All 32 [previously studied cases](../ledger-clauses/protocol.md) use their own measured hybrid input token ceiling including instructions and question. Every evidence block also has a 16,000-character ceiling. The Qwen server applied its chat template and tokenizer. Counts matched all archived hybrid requests. [Scoring](../../../scripts/ledger-first/chain_results.py) checks actual usage against estimates and caps.

The [existing local prompts, sampler and build checks](../../../scripts/ledger-first/reader.py) use temperature zero, seed 20261217, thinking off, one slot per server, possibly warm caches. Qwen4 35B A3B GSQ RCO Q2_K_XL on Radeon, build b13145-efa8709c5, has 1,100 output tokens. File identity and build were checked per call, remote weights were not rehashed. The Mac ran Gemma 4 26B A4B UD Q4_K_M, build b11669-620d2225c, with 12 output tokens. Its [weight digest](../ledger-clauses/methods.md) was verified again. Model and data sources were consulted on 17 December 2026. Direct went first on alternating pairs. Across ran afterward with reuse by exact request hash. Gemma saw only the question, reference, rubric and one answer. Whole-answer credit is 0, 0.5 or 1. Only valid paired grades enter each contrast. [Intervals](../../../scripts/ledger-first/summary_ledger.py) use 10,000 paired bootstrap samples of conversations within split, seed 20261217. With only two conversations per split they are descriptive.

## Evidence diagnostics

The [offline audit](../../../scripts/ledger-first/chain_audit.py) uses all 400 ordering and update questions with a character cap alone, then separately checks the actual 96 evidence packs with both caps. Apply [the original eligibility rules](../ledger-first/methods.md). Ordering excludes eight ambiguous and one missing case. Updates exclude ten unlabeled, nine overlapping and one ambiguous case. The [numeric test](../../../scripts/ledger-first/clause_support.py) checks source-backed reference numbers absent from the question. It cannot check signs, units, ownership or whether the reader selected the right version. Any clause from a cited message counts toward message coverage.

The [post hoc depth check](../../../scripts/ledger-first/chain_reach.py) reconstructs the same target chains in Python and checks both neighbors of every returned observation against the graph. Start simultaneously from all original hits. Count all parsed reports separately, then reports with at least one incident mention link or an original hit, regardless of reachability. Count unique positions within a given number of mention hops, with no budget, no adjacent clauses and no movement to another topic. This estimates reach, without measuring engine speed or asking a model to read the extra text.

## Reproduce

Use Bash from Hug-Mun with [the pinned environments](../ledger-query/reproduce.md). N is a NornicDB clone. P is the absolute evaluation Python path. B and F are the private BEAM and release directories. C contains the [prior blind hybrid prompts](../ledger-clauses/methods.md). Matching source files, private caches and loopback llama.cpp endpoints are needed. Configure LEDGER_READER_PORT, LEDGER_READER_KEY_FILE and LEDGER_JUDGE_PORT as before. Never disable Python assertions. Run in a new private directory to avoid stale intermediate paths.

```bash
set -euo pipefail
umask 077
D=$PWD/scripts/ledger-first
A=$PWD/evidence/chainprobe
Q=$(mktemp -d)
R=$Q/report
mkdir "$Q/source" "$R"
git -C "$N" archive e50767a95f96db85a4536309974d0d62d243c6d6 \
  go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
export GOWORK=off GOMAXPROCS=3
(cd "$Q/source"
 go test -mod=readonly -tags noui,nolocalllm -count=1 -cover "$A"/*.go
 go build -mod=readonly -tags noui,nolocalllm -o "$Q/chain" "$A/main.go" "$A/timeline.go")
"$Q/chain" < "$A/bike.jsonl" > "$R/history.jsonl"
cmp "$R/history.jsonl" notes/ai-generated/ledger-chain/history.jsonl
"$P" -m unittest discover -s "$D"
"$P" "$D/chain_ingest.py" "$F" "$Q"
"$P" "$D/chain_read.py" "$Q" "$F" "$C"
"$P" "$D/chain_cross.py" prepare "$Q" "$F"
"$P" "$D/chain_audit.py" "$Q" "$F" "$B" "$R"
"$P" "$D/clauses.py" reader "$Q" "$B"
"$P" "$D/clauses.py" judge "$Q" "$B"
"$P" "$D/chain_cross.py" reader "$Q" "$B"
"$P" "$D/chain_cross.py" judge "$Q" "$B"
"$P" "$D/chain_results.py" "$Q" "$R"
```

Local inference overlapped across the two servers. The commands above serialize roles for clarity. [Evidence module checks](../../../evidence/README.md) also exercise the separate older module pin. Raw prompts, responses, source text and model files are excluded from Git.
