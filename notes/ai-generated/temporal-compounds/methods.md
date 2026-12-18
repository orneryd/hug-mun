# AI-generated methods · Coordinated actions

Codex · 18 December 2026 · Previously exposed BEAM temporal development panel and synthetic examples · Independent review pending

[Protocol](protocol.md), [inputs](inputs.json) and [labels](labels.csv) frozen at 3859cee. [Previous speaker study](../temporal-provenance/methods.md) 6e3efec · [History importer](../temporal-history/methods.md) 9f3a1db · [Assertion snapshots](../temporal-assertions/methods.md) 485f360 · [Retrieval, decoding and model caches](../temporal-independent/methods.md) 5ebd038 · [BEAM authors, versions, rights and hashes](../beam-full/methods.md) · [Local grading changes](../temporal-coverage/README.md).

## Contract

The [parser](../../../scripts/ledger-first/compound_actions.py) recognizes a limited English subject and past predicate grammar. It attempts a split at a conjunction only if a following predicate can be recognized. A record includes the original sentence identifier, participant span, literal labels, verb and local predicate interval. A new subject replaces the earlier one. An omitted subject can inherit only through a previously emitted adjacent predicate in the same sentence. An intervening blocked predicate stops this propagation. A reported plural group stays plural. Explicit groups are kept together. He, she, they and we are not resolved to named people.

Full dates allow comparison. An explicit sequence cue can supply order without a duration. Conflicting dates suppress an order from “then”. Without such a cue a reverse calendar order can stand. This local chronological edge is a diagnostic. The answer path retains the earlier positive day calculation and requires its own evidence. Partial dates and collective subjects are insufficient for an absolute date calculation.

[Seven Lean theorems](../../../evidence/identity/Compound.lean) · [Executable](../../../evidence/identity/CompoundMain.lean) · [Axioms](compound.txt). They cover accepted nonempty source spans, preservation of source, offsets, verb and date, precedence of explicit subjects, adjacent same-source inheritance, rejected acts, absence of unsupported order and contradictory cues. These proofs assume truthful input fields and a correctly supplied previous event. They cannot prove English parsing, calendar normalization, real identity or actual occurrence. Python agreed with Lean on 1,536 combinations of gate inputs and 134 control decisions, 7,158 native clause decisions and 296 transfer decisions. The existing assertion checker also cross-checked 664 parsed query cases across four arms.

## Runs

[Controls](../../../scripts/ledger-first/compound_controls.py) load the labels after predictions. The author of the implementation saw the development examples. The [first run](scores.csv) at 320bd1a had 636 inherited actions but only three dated inherited projections, all overlapping existing records. It returned [the same predictions](credit.csv). Its [transfer test](transfer.csv) found all added actions under inheritance. This included actions following a scheduled predicate.

[Revision plan](revision-plan.md) · [Revised inventory](revised/inventory.csv) · [Tests](../../../scripts/ledger-first/test_compound_actions.py). The suffix rule incorrectly accepted “need”. A previously implemented present-tense exclusion now screens it. The initial appointment fix passed a short example but missed a real report ending with an advice question. That intermediate trial still had 21 source hits in the replacement arm. Reusing the existing question boundary rule restored the declarative part. The [revised transfer test](revised/transfer.csv) preserved all 29 changed subjects and withheld three inherited continuations after appointment phrases.

[Native import](../../../scripts/ledger-first/compound_ingest.py) reads the 100 source histories before question selection. It found 152,895 sentence contexts with a conjunction cue and parsed multiple predicates in 1,765. At least two events survived in 1,325. There were 131 dated single-actor projections, including 30 full dates. The [query trial](../../../scripts/ledger-first/compound_trial.py) reuses the previous top 24 per endpoint. The explicit and inheritance arms append only visible nonoverlapping projections. The [replacement view](revised/reassigned.csv) masks 11 older direct date associations across clause boundaries. A replacement may be unavailable or blocked. It can therefore reduce coverage. The original history remains available. [Visibility and overlap](revised/projection.csv) are measured per candidate and question.

All input packets were checked against the previous hashes and 16,000-character ceiling. All 200 answers matched the earlier version, including 199 cached Luna predictions and one direct calculation. The local Gemma grades were verified and reused. The 34 unparsed questions remain in the denominator. Three ambiguous and two missing citation mappings are excluded only from source checks. The local corrected-v1 version changes three grading inputs. Paired intervals resample conversations 10,000 times with seed 20261218. This is a cache replay of one ability. It supplies no new model inference or official benchmark result.

[Appointment diagnostic](schedule-plan.md) · [Code](../../../scripts/ledger-first/compound_schedule.py). Initially the term check required “my” inside the appointment phrase despite a separate speaker check. A dental appointment control reproduced this failure. The revised noun lookup checks ownership separately. Two appointment records yielded one unique cited match. This post hoc result leaves the primary scores intact.

[Modifier diagnostic](modifiers-plan.md) · [Examples](modifiers.csv) · [Code](../../../scripts/ledger-first/compound_modifiers.py). Only a review simulation. The failure cases were seen before designing the flag. No automatic rejection was enabled.

## Replay

Use a disposable Hug-Mun checkout with the private snapshots and cache inputs linked above. Use arm64 macOS, Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, httpx 0.29.0, snowballstemmer 3.2.1 and [Lean 4.23.0](https://github.com/leanprover/lean4/releases/tag/v4.23.0) commit 50aaf682e9b74ab92880292a25c68baa1cc81c87 on PATH. Set LEDGER_JUDGE_PORT as in the baseline for cache identification.

```bash
set -eu
w=$PWD
s="$w/scratch"
lab=$(mktemp -d)
p=$(command -v python3)
d="$w/scripts/ledger-first"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
prior="$s/temporal-assertions-v1"
last="$s/temporal-referents-v1"
hist="$s/temporal-history-v1"
prev="$s/temporal-independent-v1"
f="$s/ledger-first-2026-12-17"
b="$s/beam-full-2026-12-17"
o="$s/beam-temporal-v1"
n="$lab/notes/temporal-compounds"
mkdir -p "$n" "$LEAN_PATH"
cp "$w/notes/ai-generated/temporal-compounds"/{inputs.json,labels.csv} "$n/"
for x in temporal-assertions temporal-independent temporal-referents temporal-provenance
do
  ln -s "$w/notes/ai-generated/$x" "$lab/notes/$x"
done
for x in partial pairgate joint lead neighbor axes semantic attributes assertion-walk history-gate recheck support provenance voice compound
do
  sh "evidence/identity/check-$x.sh"
done
"$p" "$d/compound_controls.py" predict "$n" "$lab"
"$p" "$d/compound_controls.py" score "$n" "$lab"
"$p" "$d/compound_ingest.py" "$f" "$prior" "$lab" "$n"
"$p" "$d/history_trial.py" ingest "$f" "$prior" "$lab" "$n"
"$p" "$d/history_trial.py" run "$prior" "$prev" "$lab" "$n"
cmp "$lab/decisions.csv" "$hist/decisions.csv"
cmp "$lab/inventory.csv" "$hist/inventory.csv"
"$p" "$d/compound_trial.py" search "$prior" "$prev" "$lab" "$n"
"$p" "$d/compound_trial.py" grade "$lab" "$prev" "$last" "$b" "$o" "$n"
"$p" "$d/compound_transfer.py" "$prior" "$n"
"$p" "$d/compound_schedule.py" "$f" "$prior" "$prev" "$lab" "$b" "$n"
mkdir "$n/revised"
cp "$n"/{inventory,projection}.csv "$n/revised/"
"$p" "$d/compound_modifiers.py" "$f" "$prior" "$lab" "$n"
(cd "$d" && "$p" -m unittest test_compound_actions test_provenance test_support_paths test_history_records test_referents test_assertion_walk test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```

Compare the revised panel with the revised directory. Controls and proof logs are shared. The final replay matched 215 SHA-256 checks and the appointment output. All 150 focused tests passed. Ruff passed on eight Python files. No NornicDB build or manuscript edit was made.
