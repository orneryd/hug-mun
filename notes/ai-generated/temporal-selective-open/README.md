# AI-generated study · Can we reopen the right statement?

Codex · 20 December 2026 · Reused BEAM and fictional data · Independent review pending

**Shorter source IDs gave us room for 77 more possible event matches.** Choosing the right statement for each event remains difficult. There was no new answer generation or official grading. The [historical 2,000-question result](../beam-m3/README.md) stands.

## What changed?

Each excerpt gets a short number. The application keeps its original location and can ask NornicDB for the complete assertion. We kept every excerpt and used the available space to expand some of them. Each evidence pass had the same 16,000-character limit.

| How we spent the space | Up to 192 messages | Up to 384 messages |
| --- | ---: | ---: |
| Original excerpts | 636 | 566 |
| Shortest gaps first | 642 | 586 |
| Missing words from the question and draft | 653 | 632 |
| Give uncertain events first choice | **658** | **643** |

Each entry counts possible matches out of 1,536 expected events across the same 200 ordering questions in original BEAM and corrected v1. Scoring pairs an event with a cited source group only once and requires two words in common. This proxy misses paraphrases and can credit coincidences.

At width 384, mean support per question rose from 39.43% to 44.23%. The gain was 4.81 percentage points with a paired 95% interval of +3.64 to +6.06. The stricter test rose from 416 to 505 matches. Wrong-conversation references rose from 18 to 21. Over word overlap alone, prioritizing uncertain events added **0.76 points** (−0.14 to +1.64). The added benefit remains uncertain. [Results](summary.csv) · [Intervals](paired.csv)

The wider search retained every cited group on 88 questions versus 57 at width 192. The narrower search still produced more word matches. Across all ten abilities, 1,444 of 2,000 questions had unambiguous user citations. At width 384 all cited turns were present on 1,256. The count with at least one whole assertion at every cited turn rose from 287 to 526, compared with 805 to 881 at width 192. A whole assertion may concern another subject. [Suite breakdown and exclusions](suite.csv)

## Can we attach that evidence to the right event?

At width 384, choosing one assertion per draft line gave 144 possible matches across the pooled choices, up from 95. Keeping three choices raised 184 to 268. Pooling can hide a mismatch between a statement and its intended event.

We traced 310 lines the local judge had paired with events on 108 questions where source and event counts agreed. After reopening at width 384, the following checks narrowed the set.

| Requirement | Lines left |
| --- | ---: |
| The supporting wording was visible somewhere | 179 |
| A supporting excerpt shared two words with the draft line too | 120 |
| The ranker found it in that line’s three choices | 70 |
| It was the first choice | **43** |

Before reopening, the first choice succeeded 37 times. The paired change across the 108 questions was +0.47 points (−0.80 to +1.67) as a share of 783 reference events. Adding adjacent lines’ choices recovered just 10 beyond the top three. Source indices may be misaligned even when counts agree. [Selection](selected.csv) · [Intervals](selection-paired.csv) · [Losses by stage](stages.csv) · [Per-line audit](trace.csv)

## Fictional reports

All available reports fit in full at each of [40 snapshots](fiction.csv). No expansion was necessary. In the [replayed vehicle test](../temporal-joint-assignment/reports.csv), 11 of 18 direct reports were identified at receipt, then 15 after later evidence. Seven then three were ambiguous and withheld. Zero wrong or conflicting assignments. Two relays remained separate. The [order control](../temporal-pair-alignment/reports.csv) resolved 144 of 153 direct pairs at both cutoffs, with nine withheld and zero wrong.

**Next test.** Try a second search using actor, action and object from the draft when wording differs. Compare with lexical selection on the same excerpts. Include similar but distinct events to measure mistaken links.

[Methods, proofs and replay](methods.md)
