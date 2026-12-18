# AI-generated methods · Semantic verification

Codex · 18 December 2026 · Previously inspected data · Independent review pending

[Baseline and input lineage](../temporal-presupposition/methods.md) fd9ab45 · [Protocol](protocol.md) 253afb5 · [Complete coverage](extension.md) 1a4c79e · [Post hoc diagnostics](diagnostic.md) 6eaf8fd and 9bfeb11 · [BEAM authors, versions, rights and source hashes](../beam-full/methods.md) · [Corrected v1](../temporal-coverage/README.md).

## Design

The [importer](../../../scripts/ledger-first/semantic_ingest.py) reads the previous guarded inventories and verifies the input and claim hashes. The whole conversation is available, including later statements. No evaluation questions or answer labels enter ingestion. The separately frozen [synthetic cases](fixtures.csv) define support targets. A repeated assertion or a vague statement may describe the same thing and still lack sufficient support. These examples are development checks. Alias choices overlap the cases.

Across 100 conversations there were 7,369 possible premises, 2,989 eligible and 7,460 reports. The [shortlist](inventory.csv) found one or two candidates for 1,310 premises across 75 conversations. Require a different turn and same actor with a shared content word or normalized short object. Prefer matching identity, complement, object and word overlap, then proximity and source order. Keep duplicate source offsets in the trace. Cache identical prompts once. Question-time ranking is a separate operation.

[Metered Luna](../../../scripts/ledger-first/leads_luna.py) received one pair per request, no reasoning, 16 maximum output tokens, default tier, no storage. Four concurrent workers per dispatch with a shared transaction-based [meter](../../../scripts/beam-full/api.py). Responses are S for support, D for different or unsupported and U for uncertainty. Only exact S after stripping whitespace can enable promotion. The model supplies no fields.

The primary sample reserved 20 complete synthetic controls, then filled 1,180 slots by ascending input hash. On BEAM, 1,214 of 2,042 pairs were classified with 15 S, 1,194 D and five U. The remaining 828 abstained. [Sample links](sample/links.csv) · [Sample fixtures](sample/fixtures-results.csv) · [Sample hashes](sample/hashes.csv).

After enumeration and early metering, before examining votes, the extension covered the remaining 802 distinct inputs. [Full links](links.csv) include 2,042 BEAM pairs from 1,960 unique BEAM inputs plus 22 synthetic clause pairs. BEAM yielded 19 S, 2,016 D and seven U. Those 19 correspond to 18 distinct inputs about 18 premises in nine conversations. No skipped or malformed classifications. [Fixture results](fixtures-results.csv) count a case once if any extraction succeeds. Overlapping spans can produce more than one input per case. The direct full-turn probe is separate from the main clause decisions.

## Deterministic gate

The gate normalizes a small fixed vocabulary, leading number words and explicit dates in the complement. It keeps the ordered remaining tokens, including modifiers, punctuation, units and prepositions. A specific anchor requires a content term and either a second distinct term, a count or a day in each span. Inspect every report and denial under the normalized conversation, actor, action and short object key, including candidates outside the shortlist. Apply the [prior evidence rules](../../../evidence/identity/Premise.lean) for safe roles, distinct turns and wording, non-echo, compatible time, counts and complement. Reject a detected conflict or any number of admissible reports other than one. The selected report must be that witness. Joint promotion additionally requires S. This design lets Luna veto deterministic matches. It cannot establish a new equivalence beyond the accepted keys.

[Lean 4.23.0](../../../evidence/identity/Semantic.lean) checked eight new theorems over these typed inputs and rechecked ten prior ones. These cover the subset relation, mandatory S, inability of any vote to bypass the gate, anchors and witness membership, echo exclusion, no veto and exactly one witness, aligned fields and separate eligible reports. [Axiom inventory](semantic-axioms.txt) · [Executable replay](../../../evidence/identity/SemanticMain.lean). Python and Lean agreed on all 2,064 pairs in each run for admissibility, veto, witness count and both decisions. The proof assumes faithful spans, normalization, anchor flags, hashes and complete conflict groups. It provides no guarantee about English semantics or speaker reliability. A first replay exposed nested JSON tuples in the Lean output. Explicit arrays fixed serialization before comparison. The test run required rebuilding prior Lean modules. All 91 focused tests passed after that setup.

## Evaluation and diagnostics

[Reader construction](../../../scripts/ledger-first/semantic_panel.py) uses the earlier split reader with strict-field pair suggestions preserved separately. Consider only premises already visible in the evidence and sharing at least two masked content terms with the question. No candidate from the proposal or deterministic set survived this display step. All 200 packets in each experimental arm exactly matched the split baseline. No fresh NornicDB query, answer call or judge inference. The [audit](../../../scripts/ledger-first/semantic_results.py) verified 283 distinct cached Luna inputs and 280 cached local Gemma grading inputs against their hashes, responses, references, rubrics and recorded credits. Three local rubric changes were applied to unchanged answers. The source metrics exclude three ambiguous and two missing mappings.

[Per-question credit](temporal.csv) · [Selections](selection.csv) · [Packet hashes](hashes.csv) · [22-question panel](panel.csv) · [Paired credit](paired-reader.csv) · [Paired retrieval](paired-search.csv). Bootstrap draws resample whole conversations 10,000 times with seed 20261218. The joint-minus-unverified interval is mechanically zero because the packets coincide. It says nothing about the effect of a real promotion. Only differing files are retained separately for the sample.

[Failure stages](../../../scripts/ledger-first/semantic_funnel.py) apply tests cumulatively in the displayed order. Among the 225 nonduplicate action and object matches, one survived the full complement check and then failed temporal compatibility. [Full-turn probe](../../../scripts/ledger-first/semantic_qualifiers.py) restored both complete turns for all 19 S pairs, excluding trailing corpus markers. All 19 [changed to D](qualifiers.csv). The original prompt rejected every complete synthetic turn pair too.

[Revised prompt](../../../scripts/ledger-first/semantic_probe.py) clarified that A may be a request and B can contain a separate factual assertion alongside a request. [Results](probe.csv) on the full synthetic turns changed to S for two of eight intended matches and one of twelve negative cases, a copy. On the original 19 selected BEAM pairs, 11 clause votes remained S. With full turns the revised prompt gave two S, one U and 16 D. Both S votes link the same extra-shifts premise to competing reports. These exploratory single draws cannot distinguish prompt effects from sampling variation. Neither diagnostic changed scores.

[Estimated cost](usage.json) USD 0.041615125 for 2,100 successful requests including 19 full-turn checks and 79 revised-prompt inputs. No paid judge. The cumulative ceiling was USD 0.25 for this experiment.

## Offline replay

Use the [previous private environment](../temporal-presupposition/methods.md), Python 3.12.16, snowballstemmer 3.2.1 and Lean 4.23.0. Set prev to the previous study's lab, f to the ledger-first input directory, d to scripts/ledger-first, n to a private copy of this study and lab to a fresh absolute directory. Restore this study’s closed meter.sqlite and the prior reader caches. Inputs, transcripts, meter and model files remain outside Git. The commands below read only cached responses. The full meter also covers the sample.

```sh
set -eu
export LEAN_PATH="$lab/build"
mkdir -p "$lab/source" "$lab/full" "$LEAN_PATH"
ln -s "$prev/guarded" "$lab/source/guarded"
ln -s "$f/inputs" "$lab/source/inputs"
sh evidence/identity/check-semantic.sh
for target in "$lab" "$lab/full"
do
  mode=""
  if test "$target" != "$lab"
  then
    mode=--full
    cp "$lab/meter.sqlite" "$target/"
  fi
  cp -R "$prev/reader/answers" "$prev/reader/grades" "$target/"
  "$p" "$d/semantic_ingest.py" run "$lab/source" "$n/fixtures.csv" "$target" $mode
  "$p" "$d/semantic_panel.py" build "$lab/source" "$prev/reader" "$target"
  for task in answer coverage
  do
    "$p" "$d/semantic_panel.py" "$task" "$target" "$b" "$h" "$o"
  done
  "$p" "$d/semantic_panel.py" reuse "$target" "$prev/reader"
done
"$p" "$d/semantic_qualifiers.py" "$lab" "$n"
"$p" "$d/semantic_probe.py" "$lab" "$n"
"$p" "$d/semantic_results.py" "$lab" "$prev/reader" "$b" "$o" "$n"
"$p" "$d/semantic_funnel.py" "$lab" "$n"
```
