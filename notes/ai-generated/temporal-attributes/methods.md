# AI-generated methods · Three decisions for attribute evidence

Codex · 18 December 2026 · Previously inspected BEAM conversations · Independent review pending

[Protocol](protocol.md) 7e37f3c · [Diagnostics](exposure-plan.md) 99e27fe and 4c9b08d · [Frozen Luna proposals, reader, hashes and model settings](../temporal-semantic/methods.md) 3ecd521 · [BEAM authors, versions, rights and data](../beam-full/methods.md) · [Corrected-v1 scoring overlay](../temporal-coverage/README.md).

## What changed

The [replay](../../../scripts/ledger-first/attribute_trial.py) verifies the prior 2,042 BEAM pairs and 22 earlier synthetic extractions against their previous rule and joint decisions. The [new synthetic set](transfer.csv) supplies 18 additional direct pairs without Luna votes. The earlier cases count once each, including missing candidates. The new cases test decisions on supplied pairs and separately track shortlist eligibility. The previous classifier generated candidates on 10/18 and the revised importer on 18/18. Stored votes belong to the original excerpts and were never passed off as new classifications of extended text. All comparisons cover completed conversations, including later reports.

The [importer](../../../scripts/ledger-first/attribute_gate.py) keeps the original turn and offset. It can rescan the sentence suffix through adjacent qualifiers up to a new assertion or request. Both typed treatments share a fixed identifier vocabulary, aliases and field rules. To recover an initially empty numbered object, remove its numeric suffix on a temporary text copy and recheck the role, actor and object type. Extract identifiers on the original text. Keep hierarchical identifiers as strings so 2.10 and 2.1 remain distinct. Score and identifier patterns, simple destinations, day/month/year, date role, stated count and object modifiers are separate fields. A short trailing annotation has an optional role. Unparsed residual tokens must match for verification. No value is copied from a witness.

| Observed evidence | Decision |
|---|---|
| Detected denial in the same actor/action/object group or two known unequal values under a common field | Block the link |
| No conflict, but a required detail appears on only one side, relative time remains unresolved, residual tokens differ or a rival remains | Keep provisional |
| Eligible independent turns, non-copy wording, concrete matching actor/action/object, shared identifying detail, no veto, unresolved difference or rival | Verify occurrence |

A shared group uses conversation, actor, action and the final object stem. The importer requires an anchor on each side, such as an identifier, explicit count, day or multiple object terms. It checks competing reports in this group before applying the model vote. A rival without a field conflict causes abstention. A detected denial can veto an entire group. A joint decision also requires the frozen S vote. The mechanism never merges histories or infers a timestamp. Blocking a comparison is conservative. Different descriptors can describe one real object. The patterns can attach dates to the wrong action, miss negation or stop early. Neither independence of sources nor completeness of the comparison set has been established.

## Proof and checks

[Lean 4.23.0](../../../evidence/identity/Attributes.lean) checked [ten properties](attributes-axioms.txt). An absent field cannot clash. A present conflicting field blocks promotion. A required gap without another veto stays provisional. Appending an optional omission leaves the decision unchanged. Denials block. Verified decisions require all confirmation conditions. Luna cannot resolve rival reports, bypass verification or override a conflicting extension. The final theorem gives a counterexample to transitive compatibility through an unknown value.

The kernel checks a policy on aligned fields, flags and a rival count. It assumes the importer provided faithful values and assigned the right roles. It cannot prove the input text true or prove the Python parser correct. The [executable](../../../evidence/identity/AttributesMain.lean) matched all per-field conflict and gap flags and both final decisions on 4,164 clipped and extended records, plus two supplemental pairs. [Tests](../../../scripts/ledger-first/test_attributes.py) include a 432-case Python and Lean cross-check, a reproduced clipped false promotion, denial, ambiguity, sentence boundaries and transfer cases. All 98 focused tests and Ruff passed. Offline replay regenerated identical study CSVs and axiom inventory.

## BEAM and exposure

[Selection](selection.csv) used the [previous packet builder](../../../scripts/ledger-first/semantic_panel.py), unchanged associative rankings and the 16,000-character evidence ceiling. [Reader hashes](hashes.csv) and [paired grades](temporal.csv) were checked against both rubric versions. All 283 distinct answer inputs and 280 grade inputs across conditions were cached. No new NornicDB query or model inference. The [paired bootstrap](paired-reader.csv) uses 10,000 conversation draws with seed 20261218. Zero differences follow mechanically from identical packets. [Broad search](search.csv) retained 59/195 first and 75/195 top-three matches. The [22-question panel](panel.csv) stayed at 13 and 13.5.

In the [link trace](links.csv), five new blocks involved section numbers and three involved date differences. They span four conversations. Some dates refer to broader schedules, so these are rule outputs without independent identity adjudication. Of the 19 previous S votes, 13 were blocked and six stayed provisional. The [exposure diagnostic](../../../scripts/ledger-first/attribute_exposure.py) asks whether each pair could fit alone if offered. It uses the prior visible-turn, intact-span and two-term checks and opens source labels afterward. [Question-level counts](reach.csv) exclude three ambiguous and two missing mappings from citation comparisons. None of the 172 provisional links overlapped a cited turn on any eligible question. A corroboration link normally addresses one event. It need not connect the two endpoints being compared.

[Rebuilding the shortlist](../../../scripts/ledger-first/attribute_recovery.py) across all 100 inventories after numbered-object recovery made three additional premises and three reports eligible. The [two added pairs](added.csv) were both blocked. No existing pair was displaced. [Per-conversation counts](recovery.csv). The original comparison remains fixed.

## Offline reproduction

Use the [prior private environment](../temporal-semantic/methods.md), Python 3.12.16 and Lean 4.23.0. Set prev to temporal-semantic-v1 with its source links and cached reader files restored, lab to a new absolute directory and n to a copy of this study alongside the prior notes. Use the previous values of p, d, b, h and o. Run from the repository root. No hosted credentials are required.

```sh
set -eu
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir -p "$LEAN_PATH"
cp -R "$prev/answers" "$prev/grades" "$lab/"
for x in partial pairgate joint lead neighbor axes semantic attributes
do
  sh "evidence/identity/check-$x.sh"
done
"$p" "$d/attribute_trial.py" "$prev" "$lab" "$n"
"$p" "$d/semantic_panel.py" build "$prev/source" "$prev/full" "$lab"
for task in answer coverage
do
  "$p" "$d/semantic_panel.py" "$task" "$lab" "$b" "$h" "$o"
done
"$p" "$d/semantic_panel.py" reuse "$lab" "$prev/full"
"$p" -c 'from semantic_results import panel;import sys;from pathlib import Path;panel(*map(Path,sys.argv[1:]))' "$lab" "$prev/full" "$b" "$o" "$n"
"$p" "$d/attribute_exposure.py" "$prev" "$lab" "$b" "$n"
"$p" "$d/attribute_recovery.py" "$prev" "$b" "$n"
"$p" "$d/attribute_summary.py" "$lab" "$n"
(cd "$d" && "$p" -m unittest test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```
