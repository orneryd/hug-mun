# AI-generated study · Does question filtering hide useful evidence?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep the existing filter. Test focused queries with feedback on new conversations.** Restoring every deleted word completed one fewer question on 500K and tied on 1M. Removing common instructions and borrowing vocabulary from vector hits helped one question per split after packing. These are evidence counts. No answers were generated.

| Keyword rule | 500K candidates | 500K reader | 1M candidates | 1M reader |
|---|---:|---:|---:|---:|
| Current filter | 4/70 | 8/70 | 1/62 | 4/62 |
| Restore short non-stop words | 4/70 | 8/70 | 1/62 | 4/62 |
| Restore stop words of three or more letters | 4/70 | 8/70 | 1/62 | 4/62 |
| Restore every word | 3/70 | 7/70 | 1/62 | 4/62 |
| Remove the item-count instruction | 5/70 | 9/70 | 1/62 | 4/62 |
| Also remove frequent query terms | 5/70 | 9/70 | 1/62 | 4/62 |
| Current filter plus feedback | 6/70 | 9/70 | 0/62 | 4/62 |
| Focused query plus feedback | 6/70 | 9/70 | 1/62 | 5/62 |

The main test counts questions with a message from every cited group among equally many candidates. Restoring every word changed coverage by −1.43 percentage points on 500K (paired 95% interval −4.29 to 0, one informative conversation, exact sign p = 1). On 1M no complete outcomes changed. The reader stage alternates ranked messages and section openings within 20,000 characters. It can reach messages outside search results. With four ambiguous 1M conversations included, reader scores were 4–5/70 for the baseline and 5–6/70 for focused feedback.

## Where the 709 missing groups went

The [preceding diagnostic](../length/README.md) found 709 groups absent from all search lists and sharing no normalized query term. Restoring every word created overlap for 664 of them. Many matches came from common words such as “and”, “my” and “the”. Only three groups appeared in the keyword results and two survived the equal candidate cap. The focused feedback rule found 24 and retained 18. These figures count individual groups and do not imply 18 complete answers.

The short numbers removed from these questions all specified the requested list length. We found no clear example of a dropped date or personal name explaining a lost complete question. This sample offers limited evidence about queries that actually contain short names or dates.

## What changed for the reader

- 500K question 64 recovered the same third source group as in earlier experiments. Simply stripping the requested item count sufficed. On question 32, feedback recovered every group, but alternating in early messages displaced group four.
- 1M question 43 went from 11/12 to 12/12 groups. The expanded list supplied group three, while section openings covered other gaps. Feedback alone lost question 34. Focusing before expansion retained it.
- On 1M the combined method improved reader coverage from 491 to 524 of 1,355 groups. On 500K it stayed at 283 of 675. These secondary outcomes involve previously examined data and multiple comparisons.

## What to measure next

Of 137 questions with an explicit item count, all 137 matched the length of the dataset’s ordered event list, but 81 differed from the number of top-level source groups. Multiple sources can support one event. This does not establish a dataset error. [BEAM §2.4](https://arxiv.org/html/2510.27246v1#S2.SS4) aligns answer events and evaluates their sequence using Kendall’s tau-b. Our retrieval check cannot substitute for that evaluation.

Keep the existing measure for continuity. Next, compare the original and focused-feedback contexts with one fixed reader. Blind the method labels, review event matches against the actual ordered list and report missing events separately from misordered ones. Check source-to-event alignment on a sample before drawing conclusions. The evidence so far supports an application-level experiment in Hug-Mun.

[Plan](protocol.md) · [Methods](methods.md) · [All scores](summary.csv) · [Question results](by-question.csv) · [Recovery](recovery.csv) · [Annotation counts](annotations.csv) · [Run checks](checks.csv)
