# AI-generated methods · From text to evidence sources

Codex · 18 December 2026 · Previously seen data and controlled interventions · Independent review pending

[Protocol](protocol.md), [unlabelled text](inputs.json) and [reference labels](labels.csv) frozen in 87e27be. [Previous proof and study](../temporal-support/methods.md) 51967e2 · [History and correction importer](../temporal-history/methods.md) 9f3a1db · [Assertion snapshots](../temporal-assertions/methods.md) 485f360 · [Model settings, ranking and cache lineage](../temporal-independent/methods.md) 5ebd038 · [BEAM authors, data versions, licenses and hashes](../beam-full/methods.md) · [Local grading changes](../temporal-coverage/README.md).

## Rule and assumptions

The [deterministic parser](../../../scripts/ledger-first/provenance.py) recognizes explicit first-person or named observation patterns, attribution, quotation, summary and withdrawal cues. It uses an unknown category. Compound claims, unresolved pronouns and uncertainty can block linking. Claims use exact normalized text or typed person tokens. Names are local strings. Different names can refer to one person, and two people can share a name. Distinct observers may have a common source. The parser cannot establish actual independence or truth.

The log retains immutable entries. Only accepted direct observations enter the active source index. A derivative may reference one earlier matching source. A withdrawal deactivates only a unique active target and leaves the prior entries intact. This test models explicit retraction. An implied correction or a replacement of one value with another needs additional interpretation. The previous support checker evaluates the surviving paths.

[Eight Lean theorems](../../../evidence/identity/Provenance.lean) cover requirements for new observations, distinct compatible earlier sources, repeated origins, uniqueness, inherited pointers, author and temporal restrictions on withdrawals, non-writing derivatives and ambiguity. [Five more](../../../evidence/identity/SourceVoice.lean) cover quotation and indirect voice, distinct signers, typed tokens and mismatching sequence heads. [Axioms](provenance.txt) · [Voice axioms](voice.txt). The model assumes a correct active set, speaker extraction, source identity and claim equivalence. The proofs exclude regex recognition, state maintenance, hashing, and semantic validity. The [tests](../../../scripts/ledger-first/test_provenance.py) cross-check 21 voice selections. Python and Lean agreed on 1,152 combinations of extracted fields, 110 control transitions and all checked native and transfer decisions. Unknown contexts without a candidate were skipped by the executable comparison.

## Comparisons

[Controls](../../../scripts/ledger-first/provenance_controls.py) freeze predictions before opening the label file. The implementer knew the authored examples. Shared-speaker always withholds. The different-turn baseline trusts a repeated normalized substring unless the parser marks a correction. It is an intentionally simple comparator. The source-aware policy requires a remaining independent path. A blocked or unresolved target yields no reuse. These binary labels cannot measure successful withdrawal on their own. The repeated same-author case remained ambiguous.

[Ingestion](../../../scripts/ledger-first/provenance_ingest.py) verifies each input and split index against the prior inventory. It groups spans by sentence while masking internal quote punctuation. Counts describe detected contexts containing indexed material. The speaker follow-up also tags 14,914 narrowly filtered singular self-reports, including six selected endpoints. These weak labels do not produce independent support.

[Trial and grading](../../../scripts/ledger-first/provenance_trial.py) retain the prior top 24 hybrid ranks per endpoint. The importer reads all histories before this run reads questions. Baseline replay matches the prior inventory and decisions. The gate checks whether any selected assertion or its parent was withdrawn. No such withdrawal occurred. Changed predictions require new scoring. Traces cover only resolved event sources. The 199 Luna answers lack full derivation traces. The one direct elapsed calculation and all local Gemma grades were verified against the prior hashes. The 200 questions include 34 unparsed cases. Only citation checks exclude three ambiguous and two unavailable mappings. Paired 95% intervals resample conversations 10,000 times with seed 20261218. [Original comparison](paired-scores.csv) · [Speaker comparison](paired-speaker-scores.csv). Zero observed differences follow from identical predictions.

## Exploratory changes

[Speaker plan](speaker-plan.md) · [Follow-up runner](../../../scripts/ledger-first/provenance_speaker.py). The 203 transfer cases combine 29 snippets with seven attribution templates. They reuse evidence and have at most 746 characters of synthetic history. Their outcomes are correlated. No synthetic text, reference label or provenance hint enters native answer generation.

Commit 719e446 preserves the first results and two failing regression tests. A closing quotation could absorb the following sentence. A signed withdrawal could bind a pronoun to the narrator and incorrectly withdraw the narrator's claim. The fixes respect existing assertion boundaries and bind signed speech to its named speaker. Revised inventories [without](ingest-v2.csv) and [with speaker binding](speaker-ingest-v2.csv) supersede [earlier](ingest.csv) [counts](speaker-ingest.csv). Four more spans were recognized as quotations. All other trial outputs matched.

[Additional plan](attribution-plan.md) · [Controlled rewrite](../../../scripts/ledger-first/provenance_attribution.py). An explicit synthetic name replaces first-person singular forms in the 29 snippets. Six variants per snippet test two derivative types and three target conditions. This intervention supplies a common actor and can produce awkward grammar. No actor identity is inferred from these results.

## Replay

Use a disposable Hug-Mun checkout containing this note, the private caches from the linked studies and a fresh output folder. Use Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, snowballstemmer 3.2.1 and httpx 0.29.0 on arm64 macOS. Put Python and [Lean 4.23.0](https://github.com/leanprover/lean4/releases/tag/v4.23.0) commit 50aaf682e9b74ab92880292a25c68baa1cc81c87 on PATH. Set LEDGER_JUDGE_PORT as in the earlier cache configuration. No live model is needed.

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
n="$lab/notes/temporal-provenance"
mkdir -p "$n" "$LEAN_PATH"
cp "$w/notes/ai-generated/temporal-provenance"/{inputs.json,labels.csv} "$n/"
for x in temporal-assertions temporal-referents temporal-support temporal-independent
do
  ln -s "$w/notes/ai-generated/$x" "$lab/notes/$x"
done
for x in partial pairgate joint lead neighbor axes semantic attributes assertion-walk history-gate recheck support provenance voice
do
  sh "evidence/identity/check-$x.sh"
done
"$p" "$d/provenance_controls.py" predict "$n" "$lab"
"$p" "$d/provenance_controls.py" score "$n" "$lab"
"$p" "$d/provenance_ingest.py" "$f" "$s/temporal-fields-v1" "$prior" "$lab" "$n"
"$p" "$d/history_trial.py" ingest "$f" "$prior" "$lab" "$n"
"$p" "$d/history_trial.py" run "$prior" "$prev" "$lab" "$n"
cmp "$lab/decisions.csv" "$hist/decisions.csv"
cmp "$lab/inventory.csv" "$hist/inventory.csv"
"$p" "$d/provenance_trial.py" trial "$prior" "$prev" "$lab" "$n"
"$p" "$d/provenance_trial.py" grade "$lab" "$prev" "$last" "$b" "$o" "$n"
"$p" "$d/provenance_speaker.py" "$f" "$s/temporal-fields-v1" "$prior" "$prev" "$lab" "$last" "$b" "$o" "$n"
"$p" "$d/provenance_attribution.py" "$prior" "$n"
(cd "$d" && "$p" -m unittest test_provenance test_support_paths test_history_records test_referents test_assertion_walk test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```

Compare generated ingest.csv and speaker-ingest.csv with the corresponding v2 inventories. Two revised runs matched 324 checksums, including private registries and decision records. The additional attribution CSV also matched a repeat. All 139 focused tests and Ruff checks on seven new Python files passed. The study did not rebuild the database or make paid calls.
