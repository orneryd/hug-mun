# AI-generated study · When did it happen, and when did we find out?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Two clocks preserved history. They gave no retrieval gain on these BEAM questions.** The model handled a late report and a correction in a controlled example. The conversation parser rarely connected the evidence a question actually reached. This experiment measured evidence retrieval only.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Lean checks](axioms.txt) · [Previous study](../relations/README.md)

## The bike test

We gave the [probe](../../../evidence/chainprobe/timeline.go) a bike with a known identity, one status field and the following synthetic claims. The event days are offsets from a fixed date.

| Turn | What we learned | Answer for day 5 after this turn |
|---:|---|---|
| 1 | Broken on day 1 | Broken |
| 3 | Working on day 7 | Broken |
| 5 | Late report of a fix on day 4 | Fixed |
| 6 | Another day 4 claim, no explicit correction | Fixed |
| 7 | Correction to day 4, still under repair | Under repair |

Ask about day 8 after turn 7 and the answer stays **working**. PRECEDES joins days 1 → 4 → 7. SUPERSEDES points from the correction at turn 7 to the day 4 claim at turn 5. The old claim remains available for earlier cutoffs. All [81 day and turn choices](control.json) agreed across NornicDB, Lean and the Python reference. The control supplied the identity and correction flag.

## BEAM comparison

| Evidence strategy | Cross-turn PRECEDES | Cited ordering groups | Updates with all required numbers |
|---|---:|---:|---:|
| Previous four relations with history | — | 947/2,590 | 144/164 |
| Date in the event clause | 21 | 947/2,590 | 144/164 |
| Allow dates from the same turn | 132 | 947/2,590 | 144/164 |

[All 400 questions](coverage.csv) · [Changed packets](coverage-changes.csv) · [32 token-capped questions](capped.csv) · [Paired intervals](intervals.json)

Both date policies produced zero SUPERSEDES links. Neither found an eligible correction cue. The correction rule has synthetic support only. Each event-day strategy matched its report-order control byte for byte at the packet level. Relative to the previous study, the same three update packets changed under both date policies. Two of the three differed in content between the policies. No ordering packet changed. The 368-question primary subset stayed at 879/2,311 and 134/151. All 32 smaller packets matched the baseline.

## Why the score stayed flat

1. **Dates were scarce.** Of [82,543 candidate occurrences](counts.json), 452 had a usable date within the clause. Only 352 of those had a participant key. Repeated keys with distinct days yielded links in [13 of 100 conversations](graph-reach.csv).
2. **Direction was invisible to this reader.** Two strict edges ran opposite report order. Both still connected the same pair. The reader expands either way and renders quotes in report order. With the wider rule, 15 pairs differed, but none changed the neighbors reached by these questions.
3. **Search rarely landed on an endpoint.** Just [2 of 200 ordering questions](event_ordering-reach.csv) matched a strict endpoint among the 96 initial hits. Even with the wider rule only five did. The corresponding [update counts](knowledge_update-reach.csv) were six and eight.
4. **More links introduced errors.** In the [review](review.csv), one borrowed date belonged to a software policy version. Another was a deadline. Even a date in the same clause can mean a start date for an ongoing activity. Two different starts could describe separate periods or competing accounts.

**Next test.** Require the parser to point to the words connecting a date to an event. Classify the date as occurrence, start, deadline, reference or unknown. Label a blind sample before scoring. Separately test a reader that follows direction for questions about event order and follows turns for questions about mention order. Check correctness on known late reports and revisions before attributing an answer gain to either layer.
