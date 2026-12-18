# AI-generated methods · Request separation and alternate pairs

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) a0c9058 · [Additional diagnostic](diagnostic.md) 90bbd36 · [Previous study](../temporal-partial/methods.md) f9f7f36 · [Original event store](../temporal-fields/methods.md) · [BEAM authors, rights, data versions and checksums](../beam-full/methods.md) · [Corrected-v1 overlay](../temporal-coverage/README.md)

## Evidence and matching

The [importer](../../../scripts/ledger-first/request_ingest.py) checked all 100 input hashes before processing user reports without the evaluation questions. A private overlay records half-open character offsets for requests and eligible prefixes. Interrogative openings, question marks and some imperatives trigger the request path. It looks for punctuation or a conjunction followed by a request cue. Reject uncertain, negative, conditional or interrogative prefixes using English heuristics. Require actor, action and a plan or occurrence signal. Reapply the earlier time and field filters to each retained fragment. Ordinary sentences keep the earlier parser.

The 648,867 sentence candidates comprised 498,977 ordinary, 143,880 blocked and 6,010 mixed. Of the mixed group, 33 yielded no eligible assertion after validation. These are parser categories, not gold labels. An imperative can be missed, a name can resemble an auxiliary and information can appear after a request cue. [Overlap](overlap.csv) compares exact report offsets with the previous safe spans. A different boundary may describe the same event.

The [trial](../../../scripts/ledger-first/request_trial.py) reads the previous combined search packets and verifies input, event-store and overlay hashes. It replaces candidate spans overlapping a tagged sentence with just the eligible prefix fragments. Raw excerpts stay available to Luna. Up to two mixed turns sharing at least two masked question terms receive a tentative report/request annotation. Strict hints and rankings are recomputed. Both retrieval and annotation therefore change in the split condition. No new index, database query or state mutation.

Each pipeline keeps its own first two proposals. [Incomplete matching](../../../scripts/ledger-first/partial_trial.py) supplies the first different turn pair, otherwise the old third remains. For short lists a candidate may fill an earlier empty slot. The previous turn-pair diagnostic replayed exactly on all 195 scorable records. Display the source IDs in question order where either pipeline has an alternative. All 61 lists per display arm fit. The packer can clip an unprotected excerpt to stay within 16,000 evidence characters. The display controls use unchanged lists. Split alone changed 69 packets versus strict fields, and both changes together affected 105.

## Proof boundary

[Lean 4.23.0](../../../evidence/identity/Request.lean) verified [eight theorems](request-axioms.txt). Accepted report ranges end before the request text. A flagged request cannot take the ordinary route. A retained prefix requires the declarative and safety flags. A false safety flag blocks acceptance. The shortlist holds at most three pairs, preserves the first two when present and falls back to the original three when extras are absent.

[Executable replay](../../../evidence/identity/RequestMain.lean) agreed with Python on six distinct observed flag patterns representing all sentence candidates, 400 main lists and 585 diagnostic lists. The proof takes flags, offsets and pair identities as inputs. It cannot establish linguistic truth, date interpretation or the accuracy of the source IDs. [Synthetic tests](../../../scripts/ledger-first/test_requests.py) include speculation, confirmations, negation, planned dates, visibility, offsets and duplicate alternatives.

## Scoring and checks

The [shared panel](../../../scripts/ledger-first/partial_panel.py) reused the [previous Luna settings](../../../scripts/ledger-first/leads_luna.py) with 1,100 maximum output tokens and [verified local Gemma judge](../temporal-ingest/methods.md), llama.cpp b11669-620d2225c, temperature zero, seed 20261217, one slot. The 476 distinct answer inputs included 217 exact reuses and 259 new successful calls. [Estimated spend](usage.json) was USD 0.095722875 under USD 0.25. Of 468 grade inputs, 245 were new. No paid judge. All grades were present and both controls matched earlier records. Both rubrics scored identical answers. [Per-question hashes and credit](temporal.csv) · [Private file hashes](hashes.csv).

[Audit](../../../scripts/ledger-first/request_audit.py) opens source mappings only after proposal freeze. Three ambiguous and two missing mappings are excluded from source scoring. Ordered turn hits do not require complete text. [Paired intervals](paired-reader.csv) use 10,000 conversation bootstrap draws and percentile limits, seed 20261218. The display comparisons and the pool versus split follow-up are exploratory. Intervals omit model variability and multiple-comparison adjustment. [Review](review.md) and [association tests](../../../scripts/ledger-first/request_diagnostic.py) were conducted after the main comparisons.

## Replay

Use the [prior environment](../temporal-partial/methods.md) with fields set to temporal-fields-v1 and prior to temporal-partial-v1. Copy the prior pool, fields, answers and grades into an isolated lab. For offline reader replay restore this run’s additional caches and meter. Even with cached grades the grade step requires the pinned local model server. Set n to a study directory alongside temporal-partial and use absolute paths.

```sh
export LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH" "$n"
sh evidence/identity/check-request.sh
"$p" "$d/request_ingest.py" "$f" "$fields" "$lab"
"$p" "$d/request_trial.py" "$f" "$fields" "$prior" "$lab"
for task in answer coverage grade
do
  "$p" "$d/request_panel.py" "$task" "$lab" "$b" "$h" "$o"
done
"$p" "$d/request_audit.py" search "$lab" "$prior" "$b" "$n"
"$p" "$d/request_audit.py" score "$lab" "$prior" "$b" "$o" "$n"
"$p" "$d/request_diagnostic.py" "$f" "$fields" "$lab" "$b" "$n"
"$p" "$d/request_review.py" "$b" "$o" "$n"
```

An initial Lean compile encountered a reserved identifier and a failing list proof. Renaming the field and proving the two-element prefix directly resolved both. Ruff and 75 Python tests passed after building the earlier Lean dependencies. Offline replay matched the inventory, routing patterns, selection hashes and packets without new reader calls. The shared audit reproduced the previous study’s saved outputs byte for byte. No NornicDB code changes or release tests.
