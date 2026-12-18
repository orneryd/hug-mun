# AI-generated study · Can a clue stay useful without becoming a fact?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Yes for retrieval.** Keeping the broad search and giving corroborated mentions priority recovered the seven evidence groups that the earlier Qwen filter lost. It tied broad hybrid search. We measured evidence retrieval only. Answer accuracy and the truth of real-world claims remain untested.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Previous experiment](../resolve/README.md) · [16 Lean checks](axioms.txt)

## What happened to the bike?

A controlled example supplied trusted bike IDs and a single effective day. We asked NornicDB what it knew after each turn. [All nine answers](correction.csv) matched the expected history.

| After turn | Evidence | Answer |
|---|---|---|
| 1–2 | One report and a copy | Unknown |
| 3–4 | A second distinct report, then news of another bike | Broken |
| 5 | A report contradicts the first two | Unknown |
| 6 | The contradiction is withdrawn | Broken |
| 7–8 | Old reports retire. One repair report and one hope remain | Unknown |
| 9 | A second report confirms the repair | Fixed |

The earlier answers remained available. The test supplied the identities, correction times and meanings of the claims. It did not ask an AI to infer them.

## What happened on BEAM?

Across 100 conversations and 400 questions, we kept the same search results and 16,000-character ceiling.

| Extra evidence policy | Cited groups found / 2,590 | Updates with all numbers / 164 |
|---|---:|---:|
| Broad hybrid search | 1,016 | 146 |
| Earlier Qwen identity filter | 1,009 | 146 |
| Only corroborated entity mentions | 956 | 144 |
| **Both layers, priority within relevance ties** | **1,016** | **146** |
| Always put corroborated mentions first | 1,016 | 146 |

[The two layers](coverage.csv) changed 56 packets. They included 138 more [recurring passages](usage.csv) across the 400 questions. Every eligible ordering question retained exactly the same [cited groups](groups.csv) as broad search. Always promoting corroborated mentions first swapped a gain on one question for a loss on another. With the [32 individual token limits](capped.csv), the two layers still matched broad search at 66 groups and ten updates.

## Where promotion stops

Of 69,118 observations, 8,657 appeared in qualifying repeated mentions. We can verify that a phrase appeared in two distinct passages. That alone cannot identify a physical object. There were 29 pairs with a repeated numeric pattern and **zero verified object states**. The BEAM importer supplied no authoritative ID, effective day and exact claim binding for these pairs. This zero follows from the admission rule.

One pair described latency below 11 milliseconds. Another described a latency threshold. Saving either number as an exact measurement would change its meaning. See the [qualitative review](review.csv).

**Next experiment.** Collect a small, independently labeled set of changes with exact values, limits, targets, relative changes and corrections. Supply a trusted entity registry in one arm only. Measure false promotions, missed facts and historical answers separately. Keep the broad search available in both arms.
