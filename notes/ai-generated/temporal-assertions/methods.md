# AI-generated methods · Assertion-level temporal walks

Codex · 18 December 2026 · Retrospective development study · Independent review pending

[Protocol](protocol.md) 5b44168 · [Previous run and cache lineage](../temporal-independent/methods.md) 5ebd038 · [BEAM authors, data versions, rights and hashes](../beam-full/methods.md) · [Corrected-v1 sensitivity analysis](../temporal-coverage/README.md) · [Assertion segmentation](../temporal-fields/methods.md).

## Primary comparison

The [importer](../../../scripts/ledger-first/assertion_ledger.py) scans saved user assertion spans without question access. Identity is a SHA-256 digest of the conversation, turn, source start, exclusive end and exact content using the previous JSON serializer. It is stable for the same snapshot. An edit can change identity. [Per-conversation manifests](inventory.csv) hash the ordered keys, source files and private event index. Unselected assertions remain in the original private store.

- Restrict events to a narrow past-tense pronoun-led report. Screen for uncertainty, non-occurrence, prospective language, date bounds, questions and multiple or invalid dates. These are heuristic filters. An embedded date may describe a different event. Retain explicit month/day dates without assuming a year.
- A separate date can attach to an immediately adjacent assertion within one turn when there is a single eligible neighbor and that neighbor has only one proposed date. Adjacent offsets require a previous accepted event, an explicit positive whole day/week delay or next-day wording. A completed duration requires a preceding start and a single duration statement. Offsets accumulate within the same chain. An unanchored year stays unknown. No business days, calendar months or fractional delays. [Attachment inventory](attachments.csv) records direction, key and year availability. Codex reviewed the 35 extracted pairs for obvious mismatches. No independent event labels are available for these attachments.
- The [trial](../../../scripts/ledger-first/assertion_trial.py) reuses the prior [hashed rankings and controls](../temporal-independent/hashes.csv), parser and independent top 24 BGE-M3 plus BM25 reciprocal-rank lists. The [resolver](../../../scripts/ledger-first/assertion_walk.py) inherits strict qualifiers and ambiguity checks. It compares direct calendar records across different turns, then nonoverlapping assertions including same-turn pairs, then nearby and relative evidence. The original second pass removes the winner and treats either an accepted rival or ambiguity among rivals as a veto. The three arms share this rule. The importer differs from the previous run, so the previous strict verifier is a historical comparison.
- Two absolute dates on different roots allow a direct chronological step. On a common root, walk only explicit parent links and sum positive offsets. Unknown-year dates on different roots never join. Only a day question with an accepted result and space for the hint plus all supporting quotes can change the reader packet. The [audit](../../../scripts/ledger-first/assertion_audit.py) asserts exact input equality before credit reuse. Packet hashes are over evidence strings. Whole JSON file hashes can differ with key order. The experiment used application code on snapshots without new NornicDB operations.
- All 200 temporal questions in 100 completed conversations across four lengths remain in [the score table](temporal.csv). Three ambiguous and two missing source mappings affect only citation analysis. Original and corrected grades differ in their reference inputs on three questions. The audit checked 366 distinct saved Luna answer inputs and 367 local Gemma grade inputs across both prior controls and the three arms. [Model settings and prompts](../temporal-independent/methods.md) are unchanged. No live reader or judge. The zero-width intervals against split are mechanical because inputs coincide. The historical qualified_chain reader used different packets. Its three-point deficit cannot be credited to the new walk. Paired percentile intervals resample conversations 10,000 times with seed 20261218.

## What the proofs cover

[Lean 4.23.0](https://github.com/leanprover/lean4/releases/tag/v4.23.0), arm64 macOS, commit 50aaf682e9b74ab92880292a25c68baa1cc81c87. The [new 12 theorems](../../../evidence/identity/AssertionWalk.lean) build on [Endpoints.accepts](../../../evidence/identity/Endpoints.lean). They cover accepted occurrences, plan vetoes, same-turn separation, unequal identities, matched precision, supported forward steps, path sums, positive exact elapsed days, uniqueness from candidate counts, preservation of an absent clock, the two-week plus one-day example and rejection of two below-threshold rivals. [Axiom check](assertion-walk.txt).

The [executable comparison](../../../evidence/identity/AssertionWalkMain.lean) checked the walk result on 498 primary and 498 follow-up cases including abstentions. It also checked 123 supplied-endpoint controls and the [synthetic tests](../../../scripts/ledger-first/test_assertion_walk.py), including a 128-case invalidation grid. The formal checks assume the input flags, source keys, dates, clock positions, scope and support for each edge. They do not certify the Python extractor, referent resolution, completeness or truth. The auxiliary attachment, shift and rival lemmas concern their abstract definitions.

## Two exposed diagnostics

1. [Chronology](../../../scripts/ledger-first/assertion_diagnostic.py) follows the [diagnostic plan](diagnostic.md). It constructs consecutive full-date steps within each conversation. First and last identities are supplied for arithmetic only. The broken control removes the middle step. The reverse control reverses direction. [Raw cues](cues.csv) count occurrences of selected phrases in user turns. The two assertion rows count matching spans separately. Neither estimates how many answers should be possible. [Cited coverage](cited.csv) allows any occurrence in a cited turn, even the wrong event or the same event on both sides.
2. [Rivals](../../../scripts/ledger-first/assertion_rivals.py) follows the [exposed plan](rivals.md). The additional veto now requires an individually eligible alternative. The third arm also checks an immediate personal pronoun against a unique possessive role followed by a proper name in the same sentence prefix, when the question supplies a parsed object. The filter can miss competitors or reject valid pronouns. Across 332 references the original, eligibility and pronoun variants accepted 28, 30 and 29 respectively, of which 20, 22 and 21 matched the requested cited side. The only complete follow-up case was 500K-30-1. Both retrieved turns ranked first. Both revised arms produced five days and fit in the evidence budget. The numeric check requires exactly one numeric day mention in the rubric. It is a diagnostic of that value only. The saved split reader already received full credit. No follow-up hints were graded.

## Replay

Use a clean output folder and the private snapshots listed in the [baseline](../temporal-independent/methods.md). Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, snowballstemmer 3.2.1, httpx 0.29.0. Set p to the interpreter, d to the absolute scripts/ledger-first directory, s to scratch and lab to a fresh private directory. Set n to a fresh output directory beside the previous temporal-independent notes in a disposable checkout. Use the Hug-Mun source containing this note.

```bash
set -eu
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir -p "$LEAN_PATH" "$n"
prev="$s/temporal-independent-v1"
b="$s/beam-full-2026-12-17"
o="$s/beam-temporal-v1"
f="$s/ledger-first-2026-12-17"
for x in partial pairgate joint lead neighbor axes semantic attributes assertion-walk
do
  sh "evidence/identity/check-$x.sh"
done
"$p" "$d/assertion_trial.py" ingest "$f" "$s/temporal-fields-v1" "$lab"
"$p" "$d/assertion_trial.py" run "$prev" "$lab" "$n/../temporal-independent/hashes.csv"
"$p" "$d/assertion_diagnostic.py" "$lab" "$f" "$s/temporal-fields-v1" "$n"
"$p" "$d/assertion_audit.py" "$lab" "$prev" "$b" "$o" "$n"
"$p" "$d/assertion_rivals.py" run "$f" "$lab" "$prev"
"$p" "$d/assertion_rivals.py" audit "$lab" "$b" "$o" "$n"
(cd "$d" && "$p" -m unittest test_assertion_walk test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```

The initial focused controls reproduced incorrect fractional and negative offset parsing. A whole-token boundary fixed both. The first wider test run lacked older Lean objects. Rebuilding the dependencies above resolved those errors. A cache replay exposed tuple versus JSON array equality for provenance records. Canonical array serialization and a regression test fixed replay. All 115 focused tests passed. The [saved outputs](hashes.csv) and diagnostic CSVs reproduced on replay. Raw conversations, models, private keyed indices, answers and grader outputs remain outside Git.
