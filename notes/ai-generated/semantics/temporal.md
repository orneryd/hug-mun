# AI-generated follow-up · Temporal semantic indexing

Codex · 17 December 2026 · Exploratory · Independent review pending

[Illustration](temporal-search.png) · [Control protocol](time-protocol.md) · [Replay protocol](time-replay.md) · [Preceding result](README.md) · [BEAM provenance](../beam-full/methods.md)

## Can one index carry a topic and a clock?

Yes in a [controlled NornicDB query](../../../evidence/timevector/time_test.go). Each of six records has a hand-built two-coordinate topic and a two-coordinate clock. The clock is a sine and cosine pair with a 28-day period. The topic and clock blocks each have unit length. Cosine similarity between combined vectors is the average of the two block similarities. The query supplies a known topic and day, without lexical matches.

The anchor was a move on day 14. The closest records in the shared index were the wrong bike and a same-day report unavailable until day 20. Days 13 and 15 tied in clock similarity. A day 5 record on the same topic and a day 14 record on another topic ranked lower. Day 42 has the same clock coordinates as day 14.

Using db.retrieve with the red bike ID, a day 15 knowledge cutoff and strict date predicates returned day 13 for before and day 15 for after. The on-day query returned nothing until the knowledge cutoff advanced to day 20. The illustration adds a chain and a repair to tell the story. The fixture tests record selection with supplied IDs, dates and topics. It does not infer them from prose.

The [release filter regression](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/pkg/cypher/retrieve_vector_filter_test.go#L48) separately passed on 514 nearer rejections and 14 eligible vectors, both procedures, both predicates and both paging modes. This small case cannot establish performance or recall at scale. The [previous entity query](../../../evidence/chainprobe/entity.cypher) already used types and conversation scope. No physical index layout comparison was made.

## What changed on BEAM?

The [replay](../../../scripts/ledger-first/semantic_time.py) implements the predeclared comparison in Python with exhaustive dot products on [frozen BGE-M3 vectors](../beam-m3/methods.md). The earlier pipeline supplied the direct and hybrid positions. The new vector arithmetic runs outside NornicDB. Source vectors include a truncated user turn and up to 240 characters of the following reply. Only user clauses are rendered. The database control above uses different dimensions and a deliberately short cycle.

Of 400 prompts, 20 ordering questions included date pairs and one update included a single date. All came from ten 10M conversations. Selection uses the [civil date parser](../../../scripts/ledger-first/clock_dates.py). A turn needs one distinct explicit date for a bonus. Multiple dates and unknown dates receive zero bonus. No benchmark time metadata, rubric or reference was used for ranking. A mentioned date can describe a plan, example or deadline.

For a dated turn, the clock score is the dot product between its two unit clock coordinates and those of the nearest date in the requested interval. The exact day distance gates this score to zero at 90 days or more. This gives the same scalar as a clipped cosine of the distance. A time vector index is unnecessary to compute the score. The range control gives a flat bonus only inside the interval. Both add at most 0.20 to a normalized text dot product. Only the comparison against dense-only isolates that bonus. Comparison with the previous policy also changes candidate selection and order.

## Results

**The time bonus helped. A simple range check recovered three more groups than the vector.** Both beat dense search alone on this panel. The difference between the two time methods came from just one conversation.

| Method | Dated ordering groups / 333 | Full groups / 2,590 | Full complete updates / 164 | Characters across 21 |
|---|---:|---:|---:|---:|
| Current combined policy | 49 | 1,016 | 146 | 319,503 |
| Add dense observation retrieval | 49 | 1,016 | 147 | 328,954 |
| Dense with clock bonus | 73 | 1,040 | 147 | 329,649 |
| Dense with range bonus | 76 | 1,043 | 147 | 329,054 |

[Packet hashes and scores](time-packets.csv) · [Full and primary intervals](time-intervals.json)

Nineteen of twenty dated ordering questions were eligible. The extra update was already recovered by the dense control. No time bonus changed that packet. Each of the 21 affected packets was repacked under the same 16,000-character ceiling and the prior control hashes matched. The remaining 379 were carried forward unchanged. No token-matched rerun of this extension. No answer generation or judging.

Compared with dense alone, each time method improved six questions across four conversations and lost none. Conversation 10M-05 contributed 12/24 additional clock groups and 15/27 additional range groups. The full paired ordering differences were +0.93 percentage points for clock (95% interval +0.09 to +1.92) and +1.04 for range (+0.09 to +2.25). Clock minus range was −0.12 (−0.36 to 0.00). These are unadjusted conversation bootstrap intervals across the whole panel. On the 368-question primary subset, the dense, clock and range totals were 949, 969 and 972 of 2,311, respectively. Both time comparisons against dense included zero at the lower endpoint. Updates stayed at 135/151. All questions had been seen previously.

**Decision.** Keep one shared observation pool. Use explicit ranges when supplied. For a vague anchor like “around the move”, first resolve the move independently, keep competing dates when ambiguous, and test soft distance against a plain scalar distance baseline. Keep exact occurrence and report times separate. Test on new conversations before changing the database. A hit here means a cited turn appeared, without checking that the selected clause answered the question.

## Related work and reproduction

Kazemi et al., [Time2Vec](https://arxiv.org/abs/1907.05321), 2019, describe learning a time representation. Xu et al., [Inductive Representation Learning on Temporal Graphs](https://arxiv.org/abs/2002.07962), 2020, describe functional time encoding for graph attention. Abstracts consulted 17 December 2026. This fixed, untrained ranking test is independent of both models.

After [the preceding reproduction](methods.md#reproduction), set M to the earlier private BGE-M3 workspace containing cache. Run from Hug-Mun with protocol commit 97da153 plus this study's implementation.

```bash
git -C "$N" archive "$REV" testing | tar -xf - -C "$Q/source"
T=$PWD/evidence/timevector/time_test.go
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -count=1 -tags noui,nolocalllm -mod=readonly ./pkg/cypher -run '^TestDbRetrieveFilteredVectorResultsReachPastNearerRejectedVectors$'
 go test -count=1 -v -tags noui,nolocalllm -mod=readonly "$T"
 go test -count=1 -race -tags noui,nolocalllm -mod=readonly "$T"
 go vet -tags noui,nolocalllm -mod=readonly "$T")
"$P" "$D/semantic_time.py" "${args[@]}" "$B" "$M" "$Y"
```

The initial release test archive lacked the testing package. The first time control assumed the wrong Go rank type. After adding the original package and reading rank as int, both passed. Ordinary, race and vet checks passed for the time control and evidence module. All 78 Python tests passed. The image is an AI-generated illustration of the previous baseline and a synthetic story. The no-limit comparison removes the final packing limit only. Candidate selection still applies.
