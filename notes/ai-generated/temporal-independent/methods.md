# AI-generated methods · Searching independently before a temporal join

Codex · 18 December 2026 · Development study on previously inspected data · Independent review pending

[Protocol](protocol.md) 2afd0f0 · [Post-exposure amendment](amendment.md) 8c69618 · [Prior study and cached controls](../temporal-attributes/methods.md) c7db195 · [BEAM authors, splits, rights and checksums](../beam-full/methods.md) · [Local correction v1](../temporal-coverage/README.md). Reuse all 100 completed conversations across four lengths. Each contributes two temporal questions. This is retrospective and can use later reports.

## Retrieval and reader

* [Search](../../../scripts/ledger-first/independent_search.py) checks all 100 [conversation caches](sources.csv) against the [RTX BGE-M3 text snapshot](../beam-m3/methods.md). It searches each full question and each [parsed endpoint](../../../scripts/ledger-first/endpoint_refs.py) within its conversation. Per turn the search text includes up to 2,200 user and 240 subsequent assistant characters. Only user reports supply the evidence excerpts. The 34 unsplit questions retain the previous split reader and the strict-field diagnostic suggestions.
* The local [GPUStack BGE-M3 F16 conversion](https://huggingface.co/gpustack/bge-m3-GGUF/blob/2d48f1737679ad900d5c26c5aad5410e9c70fdca/bge-m3-FP16.gguf) (accessed 18 December, SHA-256 daec91ffb5dd0c27411bd71f29932917c49cf529a641d0168496c3a501e3062c) supplied 532 normalized 1,024-dimensional query vectors. Mac llama.cpp b11669-620d2225c, CLS pooling, batch up to 24. Compare the 200 complete questions against saved query vectors before using the index. [Minimum cosine](cosines.csv) 0.999990 exceeded 0.999. The earlier conversion revision remains unknown.
* Rank by BM25 on distinct query stems (k1 1.2, b 0.75, prior stop words), cosine and reciprocal rank fusion (60, top 24 per channel, positive lexical scores only, fused ties by turn). [Ranks](retrieval.csv) use Q for whole, A and B for independent fragments. [Channel results](channels.csv) allow k per fragment versus k total for the whole query. The [secondary analysis](../../../scripts/ledger-first/independent_diagnostic.py) instead compares 2k total with k per fragment, charging duplicates twice. The reader never gets citations from the answer key.
* The [packet builder](../../../scripts/ledger-first/independent_trial.py) retains the previous split introduction, protects referenced turns, the first two results on each side and accepted excerpts, then removes low-ranked unprotected turns to fit. It lists tentative candidates in question order and presents reports in conversation order. Added turns use at most 1,000 characters. Both versions reserve the space for the optional date note. Each within-version comparison changes only that note. Versus the prior reader, retrieval, hints and truncation all change. [First three ordered suggestions](selection.csv) are A1/B1, A1/B2, A2/B1. A shared turn is allowed here.
* The [combined panel](../../../scripts/ledger-first/independent_panel.py) includes pool, fields and split controls. Separate and chain share the primary selection. Qualified search and qualified chain share the amended selection. [Luna](../../../scripts/ledger-first/leads_luna.py) used the [existing prompt](../../../scripts/beam-full/answer.py), default service, reasoning disabled, no storage and 1,100 maximum output tokens. No new model-based ingestion. [Estimated additional cost](usage.json) USD 0.08070925 for 219 new inputs, 283 cached. Local [Gemma 4 26B A4B IT and model hash](../model-matrix/methods.md) used [prior grading settings](../temporal-ingest/methods.md), seed 20261217, temperature zero, thinking off, 12 tokens, scores 0, 0.5 or 1. There were 494 distinct grading inputs including 207 new ones. No paid judge. [Audit](../../../scripts/ledger-first/independent_audit.py) verifies input identities, grades and baseline equality. All 1,400 arm-question rows completed. [22-question panel](panel.csv) overlaps the full run.
* [Source scoring](../../../scripts/ledger-first/resolve_audit.py) excludes three ambiguous mappings and two missing mappings only. A hit requires at least one cited turn per group. The calendar coverage diagnostic is unchanged at 36/59. [Paired percentile intervals](../../../scripts/ledger-first/competing_audit.py) use 10,000 conversation resamples with seed 20261218. No multiplicity adjustment. The [later diagnostics](diagnostic.md) use labels only after scoring. The explicit_year column counts any parsed full date independently of safety or role. [Paired search](paired-search.csv) and [paired credit](paired-reader.csv) express intervals in percentage points.

## Verification boundary

The [resolver](../../../scripts/ledger-first/independent_gate.py) rechecks the [stored assertion](../temporal-fields/methods.md) against source offsets. Each side sees only its own reference and top 24 hybrid turns. It checks safety, known identifiers, parsed actor, action, count and calendar constraints, and plan versus occurrence. Rank matching candidates by shared stems with double weight for stems of at least five characters. Require at least two matches covering half the requested terms. A rival with a different actor or date at 80% of the best score blocks acceptance. The amendment also checks numeric literals, units and month names and tightens prospective cues.

Link only two accepted occurrences with full increasing calendar dates in distinct turns of the same conversation. Build a successor map over sorted unique eligible occurrence days in memory. This walk can cross unrelated events. It verifies chronology only. Because all eligible days enter the map, connectivity adds no independent evidence of identity or causation. The experiment used existing Hug-Mun snapshots and did not issue fresh NornicDB queries.

[Lean 4.23.0](../../../evidence/identity/Endpoints.lean) checked [nine theorems](endpoints-axioms.txt) about acceptance, veto, scope, distinctness, dated occurrences, nonempty connected forward steps and the equality of elapsed time to the sum of step lengths. The [executable checker](../../../evidence/identity/EndpointsMain.lean) agreed with Python on 166 parsed pairs per rule set. It assumes the supplied flags, ordinals and edge records. Parsing, truth, referent identity, calendar conversion and ledger completeness remain unproved.

In a [synthetic control](../../../scripts/ledger-first/test_independent.py), the report of receipt appears first. The walk follows mailing on 28 February 2024 through 1 March to receipt on 3 March. Two steps of two days give four. Tests also cover broken paths, rival dates, missing years, mismatched amounts, deadlines and a 32-case decision grid. No BEAM item reached this arithmetic.

## Private replay

Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, httpx 0.29.0, snowballstemmer 3.2.1. Use the Hug-Mun tree containing this note and the pinned inputs above. Run in a disposable checkout. Set p to the Python executable, d to the absolute scripts/ledger-first directory, s to the private scratch root, lab to a fresh directory and n to a fresh output folder. Set the same local Gemma alias as the prior run, with LEDGER_JUDGE_PORT pointing to that server. Even cached grades verify model properties. The query cache can be regenerated with BGE_URL pointing at the local embeddings endpoint and llama-server flags --embedding --pooling cls --alias bge-m3 -c 8192 -b 4096 -ub 4096 -np 1.

```bash
set -eu
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
prev="$s/temporal-attributes-v1"
f="$s/ledger-first-2026-12-17"
b="$s/beam-full-2026-12-17"
h="$s/beam-m3-2026-12-17"
o="$s/beam-temporal-v1"
mkdir -p "$LEAN_PATH" "$lab/adjust" "$n"
cp -R "$prev"/{pool,fields,split} "$lab/"
ln -s "$lab/ranks.json" "$lab/adjust/ranks.json"
# Restore this run's private answers, grades, closed meter.sqlite and vectors.npz in lab.
sh evidence/identity/check-endpoints.sh
"$p" "$d/independent_search.py" "$prev" "$b" "$h" "$lab"
"$p" "$d/independent_trial.py" build "$f" "$s/temporal-fields-v1" "$prev" "$lab"
"$p" "$d/independent_trial.py" adjust "$f" "$s/temporal-fields-v1" "$prev" "$lab/adjust"
"$p" "$d/independent_panel.py" join "$lab"
"$p" "$d/independent_panel.py" answer "$lab" "$b" "$h" "$o"
"$p" "$d/independent_panel.py" coverage "$lab" "$b" "$h" "$o"
"$p" "$d/independent_panel.py" grade "$lab" "$b" "$h" "$o"
"$p" "$d/independent_audit.py" search "$lab" "$prev" "$b" "$n"
"$p" "$d/independent_audit.py" scores "$lab" "$prev" "$b" "$o" "$n"
"$p" "$d/independent_diagnostic.py" "$f" "$s/temporal-fields-v1" "$lab" "$b" "$n"
(cd "$d" && "$p" -m unittest test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```

The first standalone replay exposed an import order dependency. Explicitly locating the embedding module fixed it. A cached replay matched the [frozen outputs](hashes.csv), packets, scores and diagnostic CSVs. It did not resample model outputs. Exact replay requires private caches and licensed inputs. No raw reports, prompts containing conversation data or weights are distributed here.
