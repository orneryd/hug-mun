# AI-generated methods · Incomplete event identities

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) b6f9d2b · [Additional diagnostic](diagnostic.md) cd6441d · [Baseline and model settings](../temporal-fields/methods.md) d340afd · [BEAM authors, data, rights and checksums](../beam-full/methods.md) · [Local corrections](../temporal-coverage/README.md) · [Search snapshot](../temporal-competing/methods.md)

## Frozen comparison

The [trial](../../../scripts/ledger-first/partial_trial.py) checked hashes for all 100 original report files and the [previously ingested assertions](../temporal-fields/inventory.csv). It read the previous keyword, vector, hybrid and graph evidence in each conversation, with the prior question splitter. The study reuses graph results. It does not issue new NornicDB queries or write identity merges.

Keep the previous combined pool and strict fields controls. Start each new arm from the strict evidence. If either question endpoint lacks actor, action or object, consider every visible assertion with at least two shared non-category terms after masking, or a complete strict match. Require matching conversation, eligible wording, no contradiction among known fields and no plan versus occurrence conflict. The word “in” in the question imposes no relation test. Unknown fields can match several reports. Pair distinct excerpts in the same conversation, allowing non-overlapping statements in a single turn. Save every surviving candidate and support link privately before truncating proposals. If there is no pair, keep the baseline.

- **Partial** scores a term with 10 points, 20 for six or more characters or 30 for an identifier. Add three per matched known field and up to nine for overlap density. Sum both endpoint scores plus their minimum. This also changes ranking weights relative to strict fields.
- **Timeline** orders distinct candidate turns into a report chain. The signed difference in positions counts the intervening steps. Add up to four points for proximity. Add six for forward report order when no full event order is available. A supported forward or reversed event interval instead gives +18 or −18. This ordering preference is questionable for symmetric “between” questions.
- **Chain** adds ten per endpoint with at least one other compatible report sharing two question terms and differing in masked text. Exclude both endpoint turns. A third report can support both for ranking. Repeated mentions may derive from a single source. Ranking does not establish independence.

Each new arm labels a proposed pair and the number of alternatives inside 16,000 evidence characters. The timeline adds report distance and event order status. Chain names supporting turns where available. The [packer](../../../scripts/ledger-first/epoch_trial.py) protects selected excerpts and may trim another quote. Hints, ranking and trimming change together. Prior lexical proposals remain in the controls. The new decision applies to 137 of 200 questions and changes evidence on 81.

## Proof and limitations

[Lean 4.23.0](../../../evidence/identity/Partial.lean) checked [12 theorems](partial-axioms.txt). A missing actor can agree with either of two distinct known actors, yet the known actors cannot corroborate one another. Forward reporting links compose. A duplicate, a single turn or fewer than two anchors cannot provide support. A confirmed witness agrees on identity and ordinal date. The interval rule rejects multiple alternatives, requires distinct supporting and endpoint turns and returns an elapsed difference only for exact ordered observations.

Python counts alternatives using scope, actor, action, object, count and ordinal for complete dated observations, retaining individual offsets otherwise. Repeated fully specified observations with identical attributes can still represent different real events. The confirmation rule also needs the requested fields and a compatible witness on the same day. [Lean replay](../../../evidence/identity/PartialMain.lean) checks typed inputs, including supplied overlap counts, copy flags, alternative counts and supporting IDs. The proofs assume correct extraction and inputs. They do not verify text meaning, candidate completeness, ranking or the assignment of those IDs.

[Tests](../../../scripts/ledger-first/test_partial.py) cover late reporting of the first event, two corroborated events three days apart, conflicting actors, copied evidence, reverse dates and missing information. The [diagnostic](../../../scripts/ledger-first/partial_diagnostic.py) replays all pairs at mapped questions. A filter reason is the first failed stage. Multiple flags at a stage are pooled over eligible snippets. The post hoc third-slot comparison consumes no extra context and has no separate reader scores.

## Evaluation

The [audit](../../../scripts/ledger-first/partial_audit.py) uses citations only after evidence freeze. Five questions without unambiguous mappings remain in grading and outside source scoring. Turn hits are proxies. Visibility permits partial excerpts. The [reader and judge](../../../scripts/ledger-first/partial_panel.py) reuse identical requests by hash, including prior answers. Each question has the same answer under the two rubric versions. Luna uses [the previous budget and decoding](../../../scripts/ledger-first/leads_luna.py) with 1,100 maximum output tokens. [Local Gemma](../temporal-ingest/methods.md) used the verified file, llama.cpp b11669-620d2225c, temperature zero, seed 20261217 and one slot. Grading is a whole-answer approximation with no arm label. The [paired bootstrap](../../../scripts/ledger-first/competing_audit.py) uses 10,000 draws of conversations, seed 20261218, 95% percentile limits in percentage points. Sequential rows compare adjacent arms. Repeated inspection, changed hints, exposure-based subsets and single generations limit generalization.

## Replay

Use the [prior environment](../temporal-fields/methods.md), prior set to temporal-fields-v1 and a separate lab with its pool, fields, answers and grades copied from prior. Preserve this run’s additional answer and grade caches and meter for offline replay. The grade command requires the pinned local server even for cache hits. The live reader requires explicit opt-in. The notes directory must exist. All path variables are absolute. Third-party text, answers, typed stores, weights and machine logs stay outside Git.

```sh
export LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH"
sh evidence/identity/check-partial.sh
"$p" "$d/partial_trial.py" "$f" "$prior" "$lab"
for task in answer coverage grade
do
  "$p" "$d/partial_panel.py" "$task" "$lab" "$b" "$h" "$o"
done
"$p" "$d/partial_audit.py" search "$lab" "$prior" "$b" "$n"
"$p" "$d/partial_audit.py" score "$lab" "$prior" "$b" "$o" "$n"
"$p" "$d/partial_diagnostic.py" "$f" "$prior" "$lab" "$b" "$n"
```

## Verification

All 15,081 typed checks and 81 interval decisions agreed in Python and Lean. These checks include self-comparisons and directional witness tests. The 12-theorem inventory passed. The 68-test run initially lacked Neighbor and Axes build products. Rebuild with the checks for pairgate, joint, lead, neighbor and axes in that order before running the regression suite. All 68 tests and Ruff passed. The diagnostic initially read a pre-scoring trace lacking source hits. It now uses the audited selection file and rechecks rankings before attributing losses.

Offline replay reproduced both frozen selection and path hashes, compared existing packets for equality and required zero new answers. [Artifact hashes](hashes.csv) cover the private replay. [Usage](usage.json) records 445 unique reader inputs, 217 reused and 228 new, estimated USD 0.083948125 under the USD 0.25 cap. Of 435 distinct local judgments, 218 were new. All scores were present and both controls matched the previous run. No database release or performance checks.
