# AI-generated methods · Context and correction events

Codex · 18 December 2026 · Retrospective, development data · Independent review pending

[Protocol and synthetic fixtures](protocol.md) 575d9c8 · [Event extension](correction-events.md) and [observed failure](amendment.md) 2f93083 · [Prior assertion study](../temporal-assertions/methods.md) 485f360 · [Cached retrieval, reader, grader and model lineage](../temporal-independent/methods.md) 5ebd038 · [BEAM authors, versions, licenses and data hashes](../beam-full/methods.md) · [Local corrected-v1 rubrics](../temporal-coverage/README.md).

## Read a history

From the Hug-Mun repository root with the private dependencies below, this example only needs the synthetic fixture.

```python
from referent_controls import fixture
from referent_extra import STORY
from referent_ingest import history

registry, events = fixture(STORY)
record = next(iter(registry))
before = history(registry, events, record, known=1)
after = history(registry, events, record, known=2)
edits = history(registry, events, record, known=4)["changes"]
assert before["value"] == "colleague:kai"
assert after["value"] == "colleague:omar"
assert edits[0]["reason"] == "I checked the calendar"
assert edits[1]["SUPERSEDES"] == edits[0]["id"]
assert len(events) == 3 and len(edits) == 2
```

The [local event log](../../../scripts/ledger-first/referent_ingest.py) is a Hug-Mun research prototype. It represents directed links by stable keys in records. It made no live database writes or schema changes. A calendar date on the event and a turn number for when it was reported serve different purposes. We have no wall-clock timestamp for the correction. The query takes a record key and report cutoff. It does not parse general natural-language correction questions.

## Identity and revisions

The [ingestion pass](../../../scripts/ledger-first/referent_trial.py) checks the frozen assertion manifests and imports all 100 conversations before looking at questions. It targets immediate personal or object pronouns following a parsed verb. It searches at most two recent sentence fragments before the event in the current report and fills unused slots from at most the immediately preceding user report if local evidence is empty and unblocked. Segmentation uses punctuation and can miss abbreviations or clauses. A current-report match takes priority over older reports.

Possessive role and name patterns supply personal candidates. A finite vocabulary of belongings and descriptors supplies physical candidates. Bike and bicycle share a type. Keys have local meaning inside one assertion history. Two matching mentions remain competitors even if their strings agree. An unsupported, hypothetical or ambiguous candidate can block a match. An exact stemmed object match must support reuse in a question. A visible source phrase is required for a new direct answer. These rules are conservative heuristics and do not guarantee real-world identity. See [inventory](inventory.csv) and [per-reference diagnostics](bindings.csv).

Reports beginning with the correction keyword get their own immutable source identifier. A narrowly formatted explicit replacement must refer to the active old value on a unique compatible event in the immediately previous user report or a revision of it. Unresolved mentions of that kind also count as possible targets. Require the same conversation, same broad type, increasing turn and a different nonempty target. Preserve the original assertion and earlier versions. Only accepted events have effect links. The first points to the original key and subsequent ones point to the previous accepted event. Only an explicit reason after “because” is recorded. Other forms of free-text revision and changes to event dates are outside this experiment.

## Checks and boundaries

[Lean 4.23.0](https://github.com/leanprover/lean4/releases/tag/v4.23.0) on arm64 macOS, commit 50aaf682e9b74ab92880292a25c68baa1cc81c87. [Thirteen theorems](../../../evidence/identity/Referents.lean) cover empty, competing, blocked and unique choices, required witnesses, rejected and accepted edits, preservation of the old log, historical and current readings, invariance under later edits, and the presence or absence of an effect link. [Axiom report](referents-axioms.txt).

The [executable checker](../../../evidence/identity/ReferentsMain.lean) compared readings on 33 synthetic event records and 31 BEAM records with Python. It also checked the reversal example and 64 combinations of edit conditions. [Tests](../../../scripts/ledger-first/test_referents.py) checked source history, stale revisions, tampered links, aliases and end-to-end queries. The abstract effect link uses report turns. The concrete log uses source hashes. Lean takes candidate generation, scope, type, support and target counts as inputs. It does not establish the accuracy of language interpretation or prove equivalence of the Python implementation. [Controls](controls.json) are generated examples. [First results](controls-initial.csv) informed the rule before [retesting](controls.csv).

## BEAM evaluation

Use the prior complete conversation snapshots and the same top 24 hybrid ranks per endpoint. The corrected rubric modifies three grading inputs and leaves the conversation unchanged. A [replay of the prior rule](../../../scripts/ledger-first/referent_audit.py) matched the previous referent decisions. The two treatments use initial bindings or final accepted revisions. Walk decisions agreed with the [previous Lean checker](../../../evidence/identity/AssertionWalk.lean) on all 498 parsed arm-question pairs. Include 34 unsplit cases for total answer credit. Three ambiguous mappings and two missing mappings are excluded from source counts only. A successful pair needs both cited groups, a verified positive day result and one matching numeric day quantity in the rubric. This quantity check cannot score general temporal reasoning.

[Decisions](decisions.csv) show 29 accepted endpoints with the earlier rule and 28 in each treatment among 332 parsed references. The one previously exposed pair, 500K-30-1, fits in the original reader evidence and reached direct execution in each arm. All other predictions use the same saved Luna answer. The direct answer was graded once with local [Gemma 4 26B A4B IT UD-Q4_K_M](../model-matrix/methods.md) because both rubrics and all direct answers were identical for this case. We verified the file hash and ran llama.cpp b11669-620d2225c, context 12,288, single slot, temperature zero, seed 20261217, thinking off, 12 output tokens, prior [grading prompt and grammar](../../../scripts/ledger-first/reader.py). Cached answers and grades were checked against task hashes and recorded credit. No paid calls or official evaluation. The split control has no graph execution. Its zero computed pairs say nothing about the reader's own ability to calculate. All paired answer differences were zero. Conversation bootstrap intervals use 10,000 draws, seed 20261218. In particular, the absence of edits makes the contrast between context and revisions uninformative about real correction handling.

[Diagnostic](cues.md) counts the first matching cue per report in raw input. The first five examples per cue type, or all if fewer, included technical material, requests and an explicit typo. No human correction labels were created. The [abstract-object follow-up](extension.md) rescanned all 166 split questions separately after reviewing 500K-21-2. One lost source was recovered and no additional chain completed. The [code](../../../scripts/ledger-first/referent_extra.py) keeps that result out of the primary scores.

## Reproduce

Use the Hug-Mun tree containing this note with the private inputs from both prior studies, Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, httpx 0.29.0 and snowballstemmer 3.2.1. Set p to the interpreter, d to the absolute scripts/ledger-first folder, s to scratch, lab to a fresh private directory and n to this note's directory in a disposable checkout. Set LEDGER_JUDGE_PORT to the local judge using gemma-ledger.gguf and the previous model alias. Full inputs, weights, private event records and responses are excluded from Git.

```bash
set -eu
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH"
prior="$s/temporal-assertions-v1"
prev="$s/temporal-independent-v1"
f="$s/ledger-first-2026-12-17"
b="$s/beam-full-2026-12-17"
o="$s/beam-temporal-v1"
for x in partial pairgate joint lead neighbor axes semantic attributes assertion-walk referents
do
  sh "evidence/identity/check-$x.sh"
done
"$p" "$d/referent_controls.py" "$n"
"$p" "$d/referent_trial.py" ingest "$f" "$prior" "$lab" "$n"
"$p" "$d/referent_trial.py" run "$f" "$prior" "$prev" "$lab" "$n"
"$p" "$d/referent_audit.py" "$lab" "$prev" "$b" "$o" "$n"
"$p" "$d/referent_extra.py" "$f" "$prior" "$prev" "$lab" "$b" "$n"
(cd "$d" && "$p" -m unittest test_referents test_assertion_walk test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```

The replay matched all generated CSVs, decision cases and 100 private registry files by SHA-256. It reused the local grade. All 120 focused tests passed.
