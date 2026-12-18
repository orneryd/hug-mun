# AI-generated methods · Participant and property selection

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 4a162f6 · [Baseline and private inputs](../shared-events/methods.md) 96693ec · [BEAM authors, splits, license and evaluator](../beam-full/methods.md) · [Frozen parsing](../ledger-query/datasets.csv) · [Question hashes](../implicit-time/inputs.csv) · [Prior event frames](../event-frames/methods.md)

## Ingest and select

The [importer](../../../scripts/ledger-first/property_ingest.py) verifies prior conversation and occurrence file hashes. A separate private index keyed by conversation and original clause joins the prior action, report clock, dates and outcome to extracted roles, metric, unit, update cues and number spans. It covers digit clauses and provisional relationships without numbers. The [manifest](stores.csv) records per-conversation counts and hashes. No question is read during ingestion. The first parser truncated a modified object in a synthetic prepositional phrase. After reproducing that failure, extend the noun phrase by one eligible word and rebuild the index before evaluation. This grammar is approximate. Possession can mean ownership, association or a component. Date detection covers only some formats. Tokenized names and spans are fallible.

[Lean](../../../evidence/identity/Property.lean) checks nonempty scope and event keys, host-reported literal equality and span bounds. A candidate also requires one metric and one value with an unambiguous provisional participant, a report flag, no recognized date or negation, and distinct roles for explicit components. Negative and uncertain observations remain retrievable. [Nine theorems](axioms.txt) cover these structural conditions and composition of a packet preservation contract. Literal extraction, linguistic meaning, uniqueness flags and the Python packer are outside that proof. The compiled selector ran on every indexed number. Each actual packet separately asserts the source turns, digit-bearing positions and size limit. No authoritative memory is created.

The [selector](../../../scripts/ledger-first/property_select.py) ranks unseen digit clauses in already selected turns. D counts shared word types with at least three characters. P adds three per shared property, two for matching units, two for matching dates and one each for joint update cues, measurement cues and reported status. R adds four for a whole participant token match, two for a part match, one for matching actor or target hints and one for a structural candidate with an explicit participant match. Break ties by overlap then earlier source position. Keep original source text in turn order. The structured index ranks excerpts and stays outside the answer context.

Try additions in rank order. If a clause cannot fit, consider removing one original nonnumeric clause with no greater word overlap. Prefer low overlap, the same turn, longer spans and earlier position in that order. Always retain every original turn. Stop after 24 additions or exhaustion. F disables exchanges. H starts from G, so it can do more work. At the baseline length G and M equal A by construction. Preserving numeric evidence favors the baseline on a literal-visibility metric. It cannot guarantee preservation of qualifications, context or correctness.

## Evaluation

The [replay](../../../scripts/ledger-first/property_replay.py) stores selections before opening scoring annotations. It reuses the exact private A, M and G positions from the previous local experiment. All 2,400 control packets must match the archived measurements and evidence hashes. [Matched](matched.csv) caps each arm at A's actual character count. [Ceiling](ceiling.csv) caps each at 16,000. [Changes](changes.csv) records displaced clauses and candidate counts. The prior NornicDB retrieval, BGE-M3 vectors and Qwen hints are upstream caches. No new database, inference, answer or judgment run.

The same 400 previously exposed questions span 100 conversations. Exclude nine ordering and 36 update prompts from the respective metrics. The primary subset omits the first two conversations per size. [Paired intervals](intervals.json) are descriptive percentile intervals in percentage points over conversations within size, 10,000 draws, seed 20261217. No multiplicity correction. The [sample](sample.csv) uses the first 12 lexicographic SHA-256 digests over conversation and clause ID among eligible candidates. Codex examined each clause and its proposed roles without seeing its retrieval rank or labels in that inspection. This was post hoc and unblinded to the hypothesis. Dates and identifiers used as measurements were counted as value errors. A plausible measurement assigned to a faulty relationship was counted as a role error. A [separate external audit](prior.md) used no input to this selector.

## Reproduce locally

Use the previous Apple silicon environment, Python 3.12.16 (NumPy 2.5.5, PyArrow 26.0.1), Lean 4.23.0 and assertions enabled. From Hug-Mun, set PREV to the previous private shared-events workspace including its corrected coverage-private.json. P, F, B and N are the interpreter, release inputs, BEAM workspace and NornicDB archive source as in the preceding study. PAST points to a separate checkout of [Past Corp b3971de](https://github.com/pastdotdev/benchmarks/tree/b3971de539aac109448f00ca124b023f2a89a7cb) containing its four published result directories. The audit reads data only. Keep excerpts, positions and per-record content private.

```bash
set -eu
umask 077
L=$(mktemp -d)
Y=$L/results
D=$PWD/scripts/ledger-first
export LEAN_PATH=$L/build PYTHONPATH=$D VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir "$L/build" "$L/stores" "$Y"
sh evidence/identity/check-property.sh
cp "$L/build/property-axioms.txt" "$Y/axioms.txt"
"$P" -m unittest discover -s "$D" -p test_property.py -v
"$P" "$D/property_ingest.py" "$PREV" "$F" "$L" "$Y"
"$P" "$D/property_replay.py" "$PREV" "$F" "$B" "$L" "$Y"
"$P" "$D/property_sample.py" "$L" "$F" >"$L/private-sample.txt"
"$P" "$D/property_prior_audit.py" "$PAST" "$B" "$Y"
"$P" scripts/verify.py --source "$N"
```
