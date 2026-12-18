# AI-generated methods · Independent event fields

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) ed2718c · [Extension](extension.md) 52ff42c · [Combined search](../temporal-competing/methods.md) a372254 · [BEAM authors, version, rights and hashes](../beam-full/methods.md) · [Correction overlay](../temporal-coverage/README.md) · [BGE-M3](../beam-m3/methods.md)

## Fixed inputs

Use the saved combined keyword, vector, hybrid and graph results from the completed import. Check all 200 baseline evidence hashes, lengths and proposed turn pairs against the previous run. Keep the 16,000 Unicode character evidence ceiling. This isolates an application experiment on existing search results. Database access promotions and temporal reads are inherited through the snapshot. No new indexing, live graph writes, model training or changes to BEAM.

The [importer](../../../scripts/ledger-first/fields_ingest.py) reads only user reports, before questions. Save scope, turn and original offsets using the prior assertion splitter. [Input and output hashes](inventory.csv) pin each conversation. English heuristics recognize a pronoun or a single capitalized actor, a stemmed action, a noun phrase up to three words, digits or a small number word, planned or reported status, date components and their relation. These fields are checked separately but share a parser. Missing actor syntax can also hide action and object. Pronouns are literal. Explicit zero and unspecified counts both encode as zero. Only positive counts constrain matches. ISO and month-first dates may be partial. Multiple dates generally disqualify an assertion. A repeated month introducing the same deadline is allowed. An extraction test caught this case before the corpus run.

## Comparison

[Resolve](../../../scripts/ledger-first/fields_trial.py) two question fragments in the same scope. Require eligible wording and equal nonempty actor, action and object. Enforce requested positive counts, plans, occurrences, calendar parts and explicit date relations except “in”. Do not supply a missing year. For two matching plans, require distinct turns, different positive amounts and distinct by/before deadlines to trigger clarification. Differing years alone count only if both are known.

1. **Pool** retains the prior proposals and evidence.
2. **Fields** prioritizes matched reports in the diagnostic ranking. Luna sees tentative hints for up to two reports per side within the budget. Protect the corresponding excerpts. Other text can be clipped to fit. Ranking, hinting and clipping effects are confounded. [Filter omissions](filters.csv) add 108 candidates without object matching and two without action matching. No other single omission adds any. Extra candidates have unknown correctness.
3. **Clarify** reuses each fields answer except for one deterministic question about competing plans. This decision replaces a response. It cannot establish what the user would have answered.

The [audit](../../../scripts/ledger-first/fields_audit.py) introduces citations after decisions freeze. Three ambiguous and two missing mappings leave 195 questions for ordered source matching. Presence of a turn allows partial text. Date visibility covers the 59 with multiple parsed target dates. [Attrition](../../../scripts/ledger-first/fields_diagnostic.py) is a post hoc, ordered check on cited turns. [Development controls](../../../scripts/ledger-first/competing_controls.py) were previously inspected. [Transfer tests](../../../scripts/ledger-first/test_fields.py) include leap days, missing dates and incompatible identities.

## Proof boundary

Lean 4.23.0 checked [nine theorems](../../../evidence/identity/Fields.lean) with an [axiom inventory](fields-axioms.txt). Typed matches respect scope, actor, action, object, requested positive count, month and strict “before”. Conflicting counts require an unspecified amount. A missing year alone cannot distinguish deadlines. Exact days require full dated observations outside plans. A blocked calculation returns nothing. Returned elapsed days add to the ending ordinal from the starting ordinal.

[Executable Lean](../../../evidence/identity/FieldsMain.lean) and Python agreed on 47,752 candidate comparisons and conflict decisions across 332 endpoints in 166 split questions. Python requires one match on each side before calling the interval rule. No BEAM pair reached it. Elapsed calculations were exercised on synthetic data only. The proofs assume valid typed inputs and ordinal conversion. They leave parsing, identity in the real world, unique selection, ranking, grading and Python equivalence beyond tested inputs open.

## Reader and uncertainty

The [panel](../../../scripts/ledger-first/fields_panel.py) covers 22 questions in 11 conversations and a [separate development example](example.csv). After seeing zero panel exposure, extend to all 200 temporal questions, two per conversation. Count each question once. [Model settings and meter](../../../scripts/ledger-first/leads_luna.py) use Luna with up to 1,100 output tokens. [Usage](usage.json) records 23 reused answers and 194 new successful requests, estimated USD 0.069456 under USD 0.25. One local clarification brings the distinct answer inputs to 218.

The [local Gemma judge and template](../temporal-ingest/methods.md) used the same verified weights and llama.cpp b11669-620d2225c. Use the same answers under original and corrected-v1 rubrics, with 217 distinct grade inputs across arms and versions. No missing grades. Judge and reader can both err. No paid judge or official score. [Paired intervals](../../../scripts/ledger-first/competing_audit.py) resample conversations with replacement 10,000 times, seed 20261218, percentile endpoints. Each arm compares with its predecessor. Intervals omit model sampling uncertainty. Repeated use of these data precludes a held-out claim.

## Replay

Use Python 3.12.16, snowballstemmer 3.2.1 and the [prior environment](../temporal-neighbor/methods.md). Use a private lab with saved answers, grades, meter and pool from this run. Set prior to temporal-competing-v1, f to ledger-first-2026-12-17, b to beam-full-2026-12-17, h to beam-m3-2026-12-17 and o to beam-temporal-v1. Set p to the interpreter, d to scripts/ledger-first and n to a fresh output directory. Use absolute paths. The [hash list](hashes.csv) covers private artifacts. No third-party text or weights in Git.

```sh
export LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH" "$n"
sh evidence/identity/check-fields.sh
"$p" "$d/fields_ingest.py" "$f" "$lab"
"$p" "$d/fields_trial.py" "$f" "$lab"
for task in answer coverage grade
do
  "$p" "$d/fields_panel.py" "$task" "$lab" "$b" "$h" "$o"
done
"$p" "$d/fields_audit.py" search "$lab" "$prior" "$b" "$n"
"$p" "$d/fields_audit.py" score "$lab" "$prior" "$b" "$o" "$n"
"$p" "$d/fields_diagnostic.py" "$f" "$lab" "$b" "$n"
```

The grade command checks local model identity even on cache hits. The first cached replay stopped with the server offline. Restarting the same judge completed the replay with identical audit output. No new Luna requests during replay. Ruff and 65 Python tests passed.
