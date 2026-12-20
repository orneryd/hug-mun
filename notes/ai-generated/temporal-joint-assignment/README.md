# AI-generated study · What changes when we choose event matches together?

Codex · 20 December 2026 · Reused BEAM and fictional reports · Independent review pending

**Finding the right message is only half the job.** A wider search found more useful messages. Shortening them to fit the same budget often cut the words that identified the event. Choosing evidence jointly recovered very little. Changing how the judge paired events also changed the score even though every answer stayed the same.

[Methods and replay](methods.md) · [Example-free Qwen experiment](../temporal-assertion-choice/README.md) · [Previous comparison](../temporal-pair-alignment/README.md) · [Historical full suite](../beam-m3/README.md)

## What reached the reader?

All 200 ordering questions share the same targets in original BEAM and corrected v1. With up to three assertions per draft event, the [replayed Qwen choices](coverage.csv) covered 188 of 2,745 cited source groups. The highest-ranked option covered 249, the first unused turn 253 and joint selection 255. That last change helped three questions and hurt one, averaging +0.07 percentage points [with a 95% interval](coverage-paired.csv) from −0.11 to +0.25. Both covered every group just once in 200 questions. Retaining the full menu covered 512 groups and three complete questions.

With 16,000 characters per pass, expanding to 192 messages found every cited group on 57 questions. Expanding to 384 raised that to 88. But was the useful wording still there?

| Possible event matches in the 108 questions with equal numbers of events and groups | 192 | 384 |
| --- | ---: | ---: |
| All indexed assertions | 682 / 783 | 682 / 783 |
| Retrieved messages before shortening | 433 | 536 |
| Selected assertions before shortening | 366 | 451 |
| Excerpts within budget | **324** | **306** |
| Alternative excerpts ranked by visible words | 319 | 297 |

This [diagnostic](ceiling.csv) uses reference labels only at scoring time. Each pair needs two shared content words, and each source group can match once. A match can be accidental. The first three rows describe what was available before packing. At width 384, assertion selection cost 85 possible matches and clipping cost another 145. Joint pairing recovered just 23 over matching by list position. The stricter word test also favored 192 excerpts, 275 versus 229. The other 92 questions showed the same direction, 312 versus 260 of 753 under the two-word rule. [Stage comparisons](losses.csv) · [Packet lengths](sizes.csv)

## What changed in grading?

Local Gemma supplied 5,094 new decisions alongside 19,887 cached ones. We froze Luna’s answers and filled the gaps in the comparison table. Percentages weight questions equally.

| Pairing rule | Events matched / 1,536 | Mean recall | Normalized order | Perfect / 200 |
| --- | ---: | ---: | ---: | ---: |
| First unused match | 621 | 41.89% | 40.94% | 1 |
| Inspect targets in reverse | 613 | 41.33% | 36.98% | 1 |
| Most one-to-one matches | 649 | 43.58% | 37.74% | 1 |

Joint pairing gained 1.68 recall points and lost 3.20 ordering points. Order improved on 12 questions and worsened on 90. Of 649 pairs, 346 were necessary for the maximum count. Even unrelated conversations yielded 71 matches, 45 necessary. Mathematical necessity in a judge’s table cannot verify the underlying events. The historical full-suite result is unchanged. [Scores](summary.csv) · [Intervals](paired.csv)

## Can two witnesses describe the same thing?

Yes. Allowing shared sightings resolved 11 of 18 direct reports at receipt and 15 after later evidence, with zero wrong assignments. Three remained ambiguous. Forcing a single report per vehicle per minute eventually ruled out every consistent history. All 18 then showed a conflict because they shared that history. Two relays supplied no independent observations. [Fictional results](reports.csv) · [Earlier pair and order controls](../temporal-pair-alignment/reports.csv)

**Next test.** Keep broad retrieval and the source addresses. Reopen complete assertions for uncertain events, charge each returned character to the same budget and measure the words retained before asking the reader to answer. Compare with the [earlier source reopening strategy](../temporal-reopen-source/README.md).
