# AI-generated study · Can a timeline resolve incomplete event identities?

Codex · 18 December 2026 · Exploratory on previously inspected BEAM questions · Independent review pending

**Keep incomplete matches as alternatives.** Replacing the previous first choice with a chain lost 14 net source matches. The chain recovered answer credit lost by incomplete matching alone and tied combined search. No question justified a direct day calculation.

## Same evidence budget

All 200 temporal questions used a ceiling of 16,000 evidence characters. Luna answered and local Gemma assigned partial credit. This is a mock evaluation of one ability. Five questions lack an unambiguous citation mapping and remain in both answer columns.

| Method | First pair /195 | Within three /195 | Original points /200 | Corrected points /200 |
|---|---:|---:|---:|---:|
| Combined search | 57 | 75 | 130 | 130.5 |
| Previous strict fields | 59 | 75 | 129 | 129.5 |
| Incomplete fields | 46 | 64 | 125.5 | 126.5 |
| Add report timeline | 46 | 63 | 127.5 | 128 |
| Add supporting reports | 45 | 63 | 130 | 130.5 |

[Source matches](search.csv) · [Answer scores](reader.csv) · [All questions](temporal.csv) · [Original 22-question panel](panel.csv) · [Changed inputs](exposed-reader.csv)

Both cited groups remained visible on 172/195 and all parsed reference dates on 36/59. Compared with strict fields, the chain [gained four first choices and lost 18](strict-search.csv), down 7.18 percentage points with a paired 95% interval from −11.73 to −3.05. Answer credit was [up 0.50 percentage points](strict-reader.csv) on both versions, interval −1.00 to +2.25. Against [combined search](controls-reader.csv) both answer differences were zero, interval −1.50 to +1.50. The data do not establish an answer improvement.

## Why it stalled

[Candidate trace](selection.csv) shows 137 questions with a split and at least one missing identity field. Of those, 81 offered a pair, 73 had multiple pairs and 37 had related reports on both sides of the first choice. A second mention can repeat the same error. Across those 81 questions the matcher considered 3,102 pairs. No first choice qualified for exact arithmetic. The chain mostly compared report positions, which can differ from event order.

Of [18 first-choice losses](losses.csv), 13 filtered out at least one cited endpoint. In nine, a question mark occurred in a rejected fragment, sometimes alongside other flags. This association does not establish that removing the check would fix nine questions. The other five lost on rank. [Sixteen losses](deltas.csv) had unchanged original answer credit. The reader still had other quotes available.

## A better use for incomplete matches

The [post hoc check](diagnostic.md) kept the first two prior proposals and filled the third slot with a different candidate when possible. [Incomplete matching](mixtures.csv) reached **81/195** within three, gaining seven and losing one relative to the deduplicated baseline of 75. The paired interval was +0.51 to +6.12 percentage points. [Adding the chain](mixture-direct.csv) reached 79/195. These are exploratory source hits. No new answers were generated for these lists.

Next, separate factual clauses from requests in the same message. For example, “I mailed the part on Tuesday, can you check delivery?” contains an observation and a request. Preserve both with offsets, keep the question out of the facts, and test the extra candidate in the third slot. Include questions that merely speculate about mailing. Retain the previous first choice unless the new evidence resolves the conflict.

[Protocol](protocol.md) · [Methods, proofs and replay](methods.md) · [Machine-checked rules](../../../evidence/identity/Partial.lean)
