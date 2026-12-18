# AI-generated study · Can a nearby statement supply a missing date?

Codex · 18 December 2026 · Exploratory · Independent review pending

**Rechecking the selected statements recovered six more exact date pairs and introduced one mismatch. Neighboring statements added none.** The primary prediction failed. Confidence in an event’s identity is still the main issue for this approach.

[Protocol](protocol.md) · [Methods and verification](methods.md) · [Ordered dates](ordered.csv) · [Reader scores](grades.csv)

## What changed

Each row used the same 200 temporal questions. Exactly 59 had one full, parseable date in each of two reference points. The first three counts partition these 59. The last column covers all 200, including one interval without two full comparison dates.

| Cumulative search | Exact ordered pair | Wrong pair | Missing a date | Cypher intervals / 200 |
|---|---:|---:|---:|---:|
| Prior calendar | 2 | 0 | 57 | 3 |
| Recheck selected assertion | 8 | 1 | 50 | 10 |
| Include neighbors | 8 | 1 | 50 | 10 |
| Include distant mentions | 6 | 2 | 51 | 9 |

The self check gained six exact pairs per 200 questions versus calendar (paired conversation bootstrap 95% interval +2 to +11). Adding neighbors changed zero packets. Distant mentions lost two correct pairs to competing dates and supplied one new incorrect pair. The original and corrected references share the same date fields. This measure ignores whether the date describes a plan, an observation or a different event on that day.

**The reader saw little change.** All variants earned 11/22 original and 11.5/22 corrected points with local Gemma. Only 1M-02-1 and 1M-18-2 changed evidence on this panel. No grades changed. [Paired comparisons](comparisons.csv) on 11 conversations cannot establish general equivalence. [Coverage](coverage.csv) held at 169/195 for cited groups and 36/59 for date visibility.

## Why April disappeared

In [500K-06-2](trace.csv), the user described five geometry problems due February 5 in turn 163 and six due April 1 in turn 575. The question identifies the topic but omits the count. BEAM cites the April plan. The fixed selection compared February 1 with February 5 and returned four days. Both dates came from the text.

Keyword search placed the April and February turns sixth and seventh. Both missed the dense and hybrid top 24. The graph recovered February through all three channels. The [earlier combined candidate pool](../temporal-ingest/README.md) preserved both relevant passages in a replay of the 16,000-character milestone packet. The April passage omits the year. This is an ambiguity worth reviewing. We made no changes to BEAM.

## What the chain did

Of [28 neighboring candidates](candidates.csv), ten had clean text and a Luna vote matching the requested role. None also passed the lexical identity check. [Dropping that requirement](diagnostic.csv) on neighbors only supplied a nearby date on five questions, all still incomplete. A longer search can also mistake a repeated description for the same event. In 500K-05-2 a distant mention supplied the wrong second date.

In [11 designed examples](controls.csv) the primary rule passed ten. Luna rejected one of two contradictory dates, leaving an apparently unanimous choice. A post hoc veto checks competing structurally eligible dates before accepting the model choice. It passed all 11 controls but reduced distant pairs from six correct and two wrong to five correct and one wrong. The veto does not check conflicts outside the retrieved candidates.

**Next test.** Preserve competing plans across channels before committing to a pair. Keep distinguishing counts and deadlines visible. Compare returning both alternatives or requesting clarification against selecting one. Measure source coverage, wrong confident answers and abstentions separately.
