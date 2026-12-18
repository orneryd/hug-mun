# AI-generated study · Find the two events before looking up dates

Codex · 18 December 2026 · Exploratory · Independent review pending

**The extra model guesses found more cited pairs, but most guesses missed at least one citation. Corrected answer credit stayed at 12/22.** No pair passed both date checks in the main run. This is a local temporal study on previously examined data.

[Protocol](protocol.md) · [Methods, sources and proof limits](methods.md) · [Decisions](decisions.csv)

## Which two events?

On [195 questions with usable citations](matches.csv), we counted a match when the selected turns covered both source groups. Ordered matches also had to put each turn in its assigned position. These are proxies for the events. A turn may mention several events, and an uncited turn may also be valid.

| Selector | Distinct pairs proposed | Covered both groups | Matched in order | Both groups per attempt |
|---|---:|---:|---:|---:|
| Earlier epoch candidates before acceptance | 37 | 13 | 12 | 35% |
| Strong lexical matches only | 15 | 14 | 13 | 93% |
| Same rules plus Qwen on unresolved sides | 110 | 44 | 38 | 40% |
| Always take first lexical choice, post hoc | 148 | 54 | 45 | 36% |

The prediction required more matches without losing precision. It failed. Of 95 extra attempts, 30 covered both groups. On the [233 unresolved sides with usable citations](sides.csv), Qwen gained 38 correct references and lost 37 relative to first choice. At pair level it gained 11 ordered matches and lost 18. This comparison includes abstention and does not establish that first choice is superior.

Of 195 questions, 169 had both cited groups in the reader evidence. That left 150 after requiring distinct cited turns, 123 after parsing two references, 81 with an ordered match available in the two shortlists and 38 selected in order. **Even perfect selection from these shortlists would miss 114 questions.** Nineteen questions require an option to select two events within the same report.

## What changed for the reader?

| [Local Gemma credit](grades.csv), 22 questions | Original | Corrected v1 |
|---|---:|---:|
| Earlier epoch | 12.5 | 13 |
| Previous quantity hints | 11.5 | 12 |
| Strong matches only | 11.5 | 12 |
| Plus fallback | 10.5 | 12 |

No strong pair appeared in this small grading panel. Fallback changed 13 packets. The two original half-point losses came from 10M-03-2 and 1M-18-2. Both readers' outputs gave the same respective answers of 11 and 47 days across conditions. The [corrected evaluation](../temporal-coverage/README.md) gave both versions full credit on those items. The score change alone cannot demonstrate a reasoning regression. [Paired intervals](comparisons.csv) · [Input and output hashes](hashes.csv)

## Where the dates went

Among the 110 distinct fallback pairs on mappable questions, just ten had a full date in each selected sentence. Eight contained all parsed target dates. None passed both event-to-date checks. Many sentences combine a factual report and a request for advice. The primary date parser rejects the entire sentence if it contains a question mark.

In a [separate diagnostic](suffix.csv), splitting off 15 trailing requests recovered three endpoint dates and one complete interval. For 500K-30-1 the two events were a visit on January 1 and a successful bake on January 6, 2024. Cypher returned five days, matching both dated milestones and the reference interval. This one inspected case did not change the graded run.

**Next experiment.** Index separate assertions inside each turn, keep the turn and character offsets as evidence, then choose the pair jointly. Allow two different assertions from one turn. Preserve distinguishing names and identifiers while withholding answer amounts. Compare against first choice with abstention matched. Keep proposed links separate from verified facts.
