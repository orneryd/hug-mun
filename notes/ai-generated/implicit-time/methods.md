# AI-generated methods · Implicit time anchors

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) eef9a66 · [First run and follow-up plan](sensitivity.md) 9cf6ad9 · [Earlier temporal study](../semantics/temporal.md) 6cd27f7 · [BEAM authors, version and rights](../beam-full/methods.md) · [BGE-M3 model and source construction](../beam-m3/methods.md) · [Frozen data](../ledger-query/datasets.csv) · [Question and vector file hashes](inputs.csv)

## Selection

The [replay](../../../scripts/ledger-first/implicit_replay.py) uses the same 400 addresses and 100 conversations as the earlier study. Questions and search inputs were already known. Frozen BGE-M3 document vectors cover up to 2,200 characters of user text and 240 of the next reply. This retrospective snapshot may contain later context. Search uses all user turns with parsed clauses. Only user text is rendered. Stored vector input digests, dimensions and normalization were checked. No search build, new inference, remote model, grader or live database write. Upstream graph and search results come from the [pinned earlier run](../semantics/methods.md). The new ranking runs in Python.

The [earlier date parser and packer](../../../scripts/ledger-first/semantic_time.py) identified 21 date-bearing prompts. For the combined panel every method reuses their saved exact-range results. The main comparison covers the other 379. Start with up to 72 previous direct positions. Add up to 24 positions, one per ranked turn, taking the remaining clause sharing the most question terms, earliest at ties. Fill with the remaining prior candidates in order, without duplicates. Fit whole clauses, render in report order. All arms have the same 16,000-character maximum. No further token-matched or answer evaluation.

## Inferred dates

The [resolver](../../../scripts/ledger-first/implicit_anchor.py) uses a full explicit day in the user's text. Conflicting days or invalid dates supply no hint. The event rule looks after a single temporal cue, ignores an initial interrogative “when”, removes common terms and maps “moved” and “moving” to “move”. All remaining words must co-occur in a dated turn. Reject questions and turns containing listed uncertainty, plan, metadata or negation cues. A single distinct remaining day is required. Equal-day copies give one candidate day. Before and after are strict, with “until” and “since” also treated as strict. Around, during, when and while use symmetric proximity. These simplifications do not resolve duration, polysemy or identity. A date in a different clause of the same turn can still be misattached.

The permissive topic rule uses the first of the top 24 semantic matches with a day and a shared content term. It allows dates from questions, examples and plans. The two proximity arms give up to 0.20 additional score using the earlier clipped cosine within 90 days or 90 user positions. The seed position receives no bonus. Nearby reports need no date for the position control. The date preference control gives every singly dated report 0.20. Stable ties keep input order. Unknown anchors fall back to the identical dense packet. No guessed date becomes a verified fact.

The [abstention audit](../../../scripts/ledger-first/implicit_diagnosis.py) looks for the same event words in all user turns before requiring an unambiguous date or applying the safety checks. [Results](unsupported.csv) are post hoc. The [small controls](../../../scripts/ledger-first/test_implicit_anchor.py) use invented scores and stories, including deliberately wrong matches. These are behavioral tests.

## Hidden dates

For the separate [masked check](masked.csv), remove date strings from the 21 questions before matching. Rank unambiguously dated turns by cosine of binary content-word sets after removing dates from the text. Require positive overlap and keep the first tie. The original question range is used to score the selected day only. No saved rankings, vectors, question categories or source labels enter this function. The random baseline sums the within-interval fractions over prompts under uniform independent selection of one dated turn per prompt. This is an expectation, not a sampled control. A wide interval is easier to hit. The one point-date question had no eligible report on that day.

## Measurement

[Packet records](packets.csv) give one row per arm for all 379 undated questions. A [group hit](../../../scripts/beam-m3/audit.py) counts coverage of benchmark source turns. Eight undated and one dated ordering question were ineligible. Thirty-six undated update questions were ineligible. [Update visibility](../../../scripts/ledger-first/clause_support.py) requires all answer numbers absent from the question but present in cited update turns to appear in the selected excerpts of those turns. No required number, missing annotations, overlaps and ambiguous references are handled by the previous eligibility checks. Hits do not establish that the right statement was selected, that its meaning was understood or that a model would answer correctly.

[Paired estimates](intervals.json) use the [earlier resampling code](../../../scripts/ledger-first/summary_ledger.py) with 10,000 conversation draws within size, seed 20261217, percentile 95% intervals in percentage points. Wins and losses count questions with net improvements or regressions. The primary subset excludes conversations 1 and 2 per size. Comparisons are unadjusted and data were previously examined.

## Follow-up checks

After observing greater use of the character budget, the [size sensitivity](sensitivity.md) retained the actual per-question length of the previous combined policy as an upper bound. Whole clauses can leave unused characters. [Capped packet rows](caps.csv) and [intervals](caps.json) compare semantic ranking, temporal hints and a shuffled control. The shuffle sorts on SHA-256 of the JSON list of scope, question and user turn position. It keeps the within-turn term overlap ranking. It is one deterministic control, without a distribution over permutations. The second run reproduced all five first-pass artifacts byte for byte.

The [number audit](numbers.csv) checks all 163 eligible undated updates from the fixed-budget dense arm. Compare the final selected clauses with complete source turns for the same positions, every candidate before packing, and every candidate plus all parsed clauses in the additional suggested turns. These last three pools are unlimited diagnostic checks. Their scores cannot be claimed under the experimental budget.

## Reproduction

From Hug-Mun, use [the previous private inputs and dependencies](../semantics/methods.md#reproduction) including the completed semantics workspace Q and the earlier BGE-M3 cache root M. F points to the release directory. Use Python 3.12.16 with assertions enabled. The previous build products are unnecessary. Keep Y outside the tracked tree.

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
Y=$(mktemp -d)
export PYTHONPATH="$D" VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$P" -m unittest discover -s "$D" -p 'test_implicit*.py' -v
"$P" -m unittest discover -s "$D" -p 'test_semantic_time.py' -v
"$P" "$D/implicit_replay.py" "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$M" "$Y"
"$P" "$D/implicit_diagnosis.py" "$F" "$Y"
for file in packets.csv masked.csv intervals.json inputs.csv trace.csv caps.csv caps.json numbers.csv unsupported.csv; do
  cmp "$Y/$file" "notes/ai-generated/implicit-time/$file"
done
"$P" scripts/verify.py --source "$N"
```
