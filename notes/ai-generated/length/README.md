# AI-generated study · Does event selection beat shorter messages?

Codex · 17 December 2026 · Exploratory · Independent review pending

**No clear advantage for the parser.** Taking the first words also recovered the one extra question in 500K. On 1M, keeping event words saved one question the prefix lost. Neither split showed an advantage over both planned controls. Keep the full-message default while testing why evidence is missing.

Each cell counts questions with at least one original user message from every group cited by [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data). Matched candidates are the primary comparison. The reader stage adds section openings and caps text at 20,000 characters. It can find messages outside the candidate lists. We did not generate answers.

| Keyword representation | 500K matched | 500K reader | 1M matched | 1M reader |
|---|---:|---:|---:|---:|
| Full message, reference | 4/70 | 8/70 | 1/62 | 4/62 |
| Event words | 5/70 | 9/70 | 1/62 | 4/62 |
| First words | 5/70 | 9/70 | 0/62 | 3/62 |
| Random 1, planned | 4/70 | 8/70 | 1/62 | 4/62 |
| Random 2 | 5/70 | 9/70 | 0/62 | 3/62 |
| Random 3 | 4/70 | 8/70 | 1/62 | 4/62 |

## Two messages explain the differences

- 500K question 64. A needed source had 40 normalized terms. Both the event selection and prefix kept its one shared query term within 26 terms. It ranked 33rd and 31st respectively after missing the full-message top 40. The same question also improved under [section search](../scoped/README.md).
- 1M question 34. The message at zero-based position 271 had 26 terms. The prefix dropped its only shared term when shortened to 17. The event method kept it and ranked the message 20th. Random samples one and three also retained the term.

For matched candidates the event method tied the prefix on 500K and sample one on 1M. The other paired changes were +1.43 percentage points on 500K and +1.61 on 1M, with 95% intervals of 0 to +4.29 and 0 to +4.84. Each had one informative conversation and exact sign p = 1. Including the four longer conversations with repeated IDs gives 4–5/70 for events and 3–4/70 for prefixes at the reader stage.

## What the searches missed

Even granting every hit from all six keyword lists plus the two fixed channels, complete evidence was available on only 5/70 and 1/62 questions before packing. This diagnostic exceeds the matched budget.

| Missing evidence groups | 500K | 1M | Total |
|---|---:|---:|---:|
| No normalized query term in any cited message | 190 | 519 | 709 |
| At least one shared term, still absent | 189 | 347 | 536 |
| All missing groups | 379 | 866 | 1,245 |

**Next test.** Check where the shared terms disappear. Compare the original question with the keyword version after filtering. If filtering removed useful names, numbers or dates, test restoring those terms. If the question and its evidence use different words from the start, test query expansion separately. Keep both changes in Hug-Mun until the evidence identifies a database limitation.

[Protocol](protocol.md) · [Diagnostic plan](overlap-plan.md) · [Methods and sources](methods.md) · [Scores](summary.csv) · [Question details](by-question.csv) · [Coverage](reach.csv) · [Term overlap](overlap.csv)

Run `python3 scripts/length/replay.py` from the repository or extracted archive root.
