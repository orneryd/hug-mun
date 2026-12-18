# AI-generated study · Can a correction reach an older event?

Codex · 18 December 2026 · Previously inspected BEAM temporal questions and synthetic histories · Independent review pending

**Yes on structured examples. No measured answer gain on BEAM.** Searching the history gave the right outcome in 28 of 28 frozen examples, up from 16 with only the previous report. The strict parser found no usable state correction in the original conversations. The benchmark therefore tells us little about correction accuracy.

[Methods and replay](methods.md) · [What changes downstream after a correction?](ancs.md) · [Frozen protocol](protocol.md)

## One example

In February I rated the studio fair. In March I rated it excellent. In April I said my February rating should have been poor.

| Question | Answer |
|---|---|
| What did I think in February, according to what I had said by March? | Fair |
| What was my February rating after the April correction? | Poor |
| What is my latest rating? | Excellent |
| What changed in April? | The February record. The March observation still stands. |

The new rule looks for one compatible event. If two reports fit the same day it refuses to guess, even if the proposed old value matches just one. It retains the attempted correction for later review.

## Controlled results

| Test | Previous report only | Whole history |
|---|---:|---:|
| [Frozen examples](controls.csv) | 16/28 | 28/28 |
| [Repeated template around 100 real histories](challenge.csv) | 0/100 | 100/100 |
| [Synthetic histories with 250 competing ratings each](stress.csv) | Unmeasured | 100/100 |

The middle test put 94 to 11,858 real user reports between planted observations and their corrections. All 200 intended updates applied with zero wrong writes in the whole-history arm. Only the planted observations matched the parser. This isolates distance. The [additional test](stress-plan.md) challenged the selector with repeated ratings, changes of actor, owner, action and subject, stale updates and duplicate dates. These are constructed examples with known targets.

## Original conversations

| Rule | Endpoints matching a cited turn | Correct elapsed pairs with cited sources | Original / 200 | Corrected / 200 |
|---|---:|---:|---:|---:|
| Previous revisions | 20 | 1 | 133 | 133.5 |
| Include abstract possessions | 21 | 1 | 133 | 133.5 |
| Also search older records | 21 | 1 | 133 | 133.5 |
| Also use a nearby subject | 21 | 1 | 133 | 133.5 |

[Per question](credit.csv) · [Totals](scores.csv) · [Paired comparisons](paired-scores.csv) · [Intake counts](inventory.csv)

The extra match was a previously seen reference to risk tolerance (500K-21-2). It recovered a loss from the [prior study](../temporal-referents/README.md). It supplied only one end of the comparison. The single complete five-day calculation (500K-30-1) was already known. The preset target of another correct pair was missed.

Across 163,559 user reports, one began with the correction cue. It clarified a request and supplied no usable replacement. The earlier extraction contained 1,330 dated occurrences. We resolved four immediate pronoun references instead of two. A [follow-up search](ratings-plan.md) through 727,199 assertion spans found [four fractional ratings](ratings.csv), all missing a year and outside mapped citation turns. None qualified for the planned transfer check. The next ingestion test should preserve partial dates and test when surrounding evidence justifies a year.

The evidence ceiling stayed at 16,000 characters. Every answer matched the prior run. We reused 199 Luna answers and local Gemma grades after hash checks. The analysis covers one BEAM ability, with a separate local correction to the grading rubric. No new model requests or official evaluation.
