# AI-generated methods · Measurements and report chains

Codex · 17 December 2026 · Exploratory · Independent review pending

[Original protocol](protocol.md) a48c94d · [Embedded checks](live-plan.md) c44e30d · [Live ranking](access-plan.md) 4509cde · [Combined check](combined-plan.md) 58efc0a · [Earlier study](../event-properties/methods.md) cea2de1 · [BEAM paper, data, attribution and rights](../beam-full/methods.md)

## Measurement extraction

The [importer](../../../scripts/ledger-first/binding_ingest.py) joins the prior private [event records](../shared-events/stores.csv) and [literal spans](../event-properties/stores.csv) on conversation and clause. It checks their hashes and the [raw inputs](../ledger-query/datasets.csv). Each indexed position retains the original source and span via the ordered value list. It extracts local measurement grammar, an optional subject hint, report turn and explicit civil-day bounds. Decimal scaling converts percentages to fractions, time to seconds, weight to kilograms and distance to metres. Currency symbols stay separate where the currency is ambiguous. Ordinary counts key on their plural noun. Parsing is English-specific and incomplete. The unit table is a whitelist. Some spellings are ambiguous.

Reject a rank bonus for recognizable identifiers and dates, incompatible or missing units, plans, negatives, relative changes and prior values. Keep their raw sources. The host infers lexical attachment from local patterns. A supported measurement can remain anonymous. It cannot establish an entity's verified state. [Counts and index hashes](stores.csv) are per conversation. A candidate here is a local value and property pair, a weaker condition than the prior [whole participant requirement](../event-properties/methods.md). Do not compare admission totals as accuracy.

## What Lean checks

[Ten theorems](axioms.txt) in [Binding.lean](../../../evidence/identity/Binding.lean) cover required evidence flags, unit compatibility, exclusion of deltas and prior levels, report cutoffs, conditional day bounds, exclusive interval end, unknown start, slot identity in conflicts, explicit revisions and disjointness of replacement and simultaneous conflict. An undated query can retrieve a report without asserting currency. With a supplied day, a positive start and containment in the half-open period are required for the measurement bonus. An explicit day snapshot covers one day. Open end is encoded by zero. Date phrases without a supported cue do not establish validity. The single-day query check uses the earlier [date parser](../../../scripts/ledger-first/semantic_time.py). Multiple distinct query days do not select a single instant.

For conflict checks, require two different sources, same scope, a nonempty common subject, same metric and canonical unit, unequal canonical value strings and both observations visible on the requested day. A replacement requires an explicit reference, increasing report sequence and touching valid intervals. No revision references were invented from BEAM. Conflict and replacement verdicts were exercised on [constructed controls](../../../scripts/ledger-first/test_binding.py). The compiled selector checked each extracted number and rechecked relevant candidates at retrieval. Its inputs include the host's grammar, source, clock and normalization decisions. It cannot establish their truth. The proof does not cover the database implementation.

## Matched replay

The [runner](../../../scripts/ledger-first/binding_replay.py) reconstructs the prior eight packets per question per budget from frozen positions, checking all 6,400 measurements and digests. A is the hybrid, dense and date baseline. G expands A with the earlier protected graph. D is A with digit selection by question word overlap. P adds lexical measurement cues, R adds old participants, F disallows swaps, M uses numeric neighbors and H applies R to G. The first-stage search is cached. Only user text enters the rendered evidence. Internal indexes and computations have additional costs.

U adds three ranking points to D for a matching metric or counted noun and two for a matching canonical unit. T also requires visibility under the report cutoff and any single-day bound. X uses T on G. A restriction can remove a bonus while leaving the excerpt accessible. The [selector](../../../scripts/ledger-first/property_select.py) can add up to 24 whole clauses and exchange at most one original nonnumeric clause per addition, retaining the original turns and digit clauses. Even unchanged turn coverage can hide loss of explanatory text. G can use more retrieval work. All arms have the same rendered character cap within a comparison. They need not consume identical lengths.

[Matched](matched.csv) uses A's length per question. [Ceiling](ceiling.csv) uses 16,000 characters. [Selection diagnostics](changes.csv) track swaps and bonuses. Scores count the presence of a cited turn in each event group or all required numeric literals in excerpts of cited user turns. Among 400 previously exposed prompts from 100 conversations, nine ordering and 36 update cases are ineligible for their respective measurements. The primary subset excludes the first two conversations per size. [Paired intervals](intervals.json) use prior 95% percentile bootstrap over conversations within size, 10,000 draws, seed 20261217, without multiplicity adjustment. No answers, judges, paid APIs or new embedding generation.

[Review](review.csv) uses the prior twelve clause hashes and twenty new admitted clauses in ascending digest order. Codex reviewed the measurement, relationship and validity against the excerpt alone. Any incorrect retained measurement makes a clause an error. Incomplete context or an ambiguous assertion is unclear. The fresh examples had no admitted date bounds. The reviewer knew the method and saw no ranks or task labels in the inspection. This sample is neither blinded human adjudication nor a precision estimate for the full corpus.

## Embedded integration and live replay

Frozen NornicDB [release/v1.5.6 revision 545e2f4](https://github.com/orneryd/NornicDB/tree/545e2f40936d8df27c9dc486d2f58d42d27e5bc2), checked 17 December 2026. See [snapshot semantics](https://github.com/orneryd/NornicDB/blob/545e2f40936d8df27c9dc486d2f58d42d27e5bc2/docs/user-guides/historical-reads-mvcc-retention.md) and [promotion policy](https://github.com/orneryd/NornicDB/blob/545e2f40936d8df27c9dc486d2f58d42d27e5bc2/docs/user-guides/promotion-policies.md). A private module replacement linked an archive of this commit. No product source edits. The older hybrid search cache remains fixed. This tests a live embedded traversal after hybrid selection, without repeating first-stage vector search, server authorization, Bifrost or inference.

The [first probe](../../../evidence/accessprobe/binding_test.go) checked one constructed case and [71 pairs](pairs.csv) selected by [property and unit](../../../scripts/ledger-first/binding_live.py). Of those, 33 shared a nonempty provisional subject. Each test used a fresh in-memory Badger database, [the existing access policy](../../../evidence/accessprobe/main.go), a composite index and temporal.epoch. Snapshot reads before and after insertion checked visibility across a gap, rejected overlapping insertion, graph history, scalar projection and full node materialization. [Observed counts](live.csv) track the later node. Three historical node reads activate review_tier. Three current reads bring the count to six. Source properties are unchanged.

The [panel probe](../../../evidence/accessprobe/retrieval_test.go) uses fresh per-conversation stores. Retain the first admitted measurement per metric, canonical unit and report turn. Create a single-turn interval [turn, turn+1) per report and link successive observations of that metric and unit across gaps. These edges express report order, including across subjects. They are ordinary node relationships. An overlap in a source's report slot is distinct from an overlap of two states of a real object. The source report axis, effective dates and database commit timestamps are three different clocks.

The [panel builder and independent checker](../../../scripts/ledger-first/binding_panel.py) pass A clause keys into a one-hop NEXT_REPORT traversal using db.temporal.asOf at the completed import snapshot. A full node return triggers ON ACCESS. The accumulator is flushed after the query. Use the resulting access-count deltas, check cardinality against returned rows and verify each touched source and counter against an independent traversal. The policy threshold is three. The session uses the four questions in original index order. Earlier questions can affect later promotion. This tests stateful recall, without evidence of additional independent support.

The [access log](access.csv) covers all 400 questions. L adds the new live candidates to T's pool and one point for a linked position. W adds another point for promotion. Z applies W to G, reusing the original A seeds. Links already in the base are excluded. G's extra turns can remain through swaps even if particular nonnumeric clauses change. The query-time date restriction controls only the measurement bonus. General source and association retrieval remain possible. The first export accidentally keyed new links by read count. The selector stopped before scoring on a missing key. Rebuilt that map from the checked source identifiers, asserted equality with the independently expected set and added a regression test. Extending with Z preserved all existing packets and score rows.

[Live matched packets](access/matched.csv) · [Live ceiling packets](access/ceiling.csv) · [Live changes](access/changes.csv) · [Live intervals](access/intervals.json)

## Reproduction

From Hug-Mun use the [prior private workspaces](../event-properties/methods.md) including PREV (shared events), PR (event properties), F (release inputs), B (BEAM), N (NornicDB checkout) and P (Python 3.12.16 with NumPy 2.5.5 and PyArrow 26.0.1). Use Apple silicon, Lean 4.23.0 and Go 1.27.4. Keep all intermediate files private. The importer prints the review excerpts after building the index. No public quotes or raw prompts.

```bash
set -eu
umask 077
L=$(mktemp -d)
Y=$L/results
D=$PWD/scripts/ledger-first
mkdir "$Y" "$L/build" "$L/stores" "$L/release"
export LEAN_PATH=$L/build PYTHONPATH=$D VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=2
sh evidence/identity/check-property.sh
sh evidence/identity/check-binding.sh
cp "$LEAN_PATH/binding-axioms.txt" "$Y/axioms.txt"
for t in test_binding test_property test_semantic_time test_implicit_anchor
do
  "$P" -m unittest discover -s "$D" -p "$t.py"
done
"$P" "$D/binding_ingest.py" "$PREV" "$PR" "$F" "$L" "$Y" >"$L/ingest.log"
"$P" "$D/binding_replay.py" "$PR" "$F" "$B" "$L" "$Y"
"$P" "$D/binding_live.py" select "$L" "$Y"
"$P" "$D/binding_panel.py" prepare "$L" "$Y"
git -C "$N" archive 545e2f40936d8df27c9dc486d2f58d42d27e5bc2 | tar -x -C "$L/release"
cp evidence/go.mod "$L/check.mod"
cp evidence/go.sum "$L/check.sum"
(
  cd evidence
  go mod edit -modfile="$L/check.mod" -replace=github.com/orneryd/nornicdb="$L/release"
  export GOFLAGS="-mod=readonly -modfile=$L/check.mod -tags=noui,nolocalllm -p=2"
  export HUG_MUN_MEASURES=$L/cases.json HUG_MUN_PANEL=$L
  go test -count=1 -v ./accessprobe >"$L/integrated.log"
  echo 0 >"$L/integrated.status"
  go test -count=1 ./...
  go vet ./...
  go test -count=1 -race ./...
)
"$P" "$D/binding_live.py" audit "$L" "$Y"
"$P" "$D/binding_panel.py" audit "$L" "$Y"
"$P" "$D/binding_replay.py" "$PR" "$F" "$B" "$L" "$Y" --live
"$P" "$D/binding_audit.py" "$L" "$Y" "$F" "$PWD/notes/ai-generated/measure-bindings/review.csv"
"$P" scripts/verify.py --source "$N"
```
