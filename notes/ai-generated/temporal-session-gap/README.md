# AI-generated study · Can a second search find missing discussions?

Codex · 20 December 2026 · Reused BEAM questions and fictional reports · Independent review pending

**Use explicit question dates to guide search.** In the 20 ordering questions with two usable dates, favoring discussions in that range on page two improved the wording match from 47 to 77 of 222 expected events. Using both pages and opening more discussions reached 87. Every one of these questions came from the longest conversations. This test cannot separate question style from length. None matched every expected event.

On the other 180 ordering questions the date rule left the results unchanged. Looking for missing discussion openings regardless of date had mixed effects. Keep that rule experimental.

[Plan written before scoring](plan.md) · [Totals](order-total.csv) · [Paired comparisons](changes.csv) · [Per question](ordering.csv) · [By length](breakdown.csv) · [All categories and rubric versions](suite.csv)

## Where the evidence went

All methods had two pages of at most 16,000 characters including handles, up to 192 candidate reports per page. The third column gives each question equal weight. The last two columns ask whether every cited user report was at least partly visible, then whether each had at least one intact assertion.

| Retrieval | Event matches / 1,536 | Mean coverage | All reports / 1,444 | Intact / 1,444 |
|---|---:|---:|---:|---:|
| Discussion openings | 712 | 49.76% | 1,170 | 1,157 |
| Date priority on page two | 742 | 50.79% | 1,171 | 1,158 |
| Missing openings on page two | 708 | 49.20% | 1,205 | 1,148 |
| Both rules on page two | 749 | 50.53% | 1,207 | 1,149 |
| Date priority on both pages, missing on second | 759 | 51.05% | 1,209 | 1,152 |

The planned combined test gained 0.77 percentage points against ordinary openings (paired 95% interval −1.36 to +2.92, 48 wins, 112 ties, 40 losses). The direction is uncertain. Date priority alone gained 1.03 points (+0.63 to +1.43, 11 wins, 189 ties, zero losses). These are descriptive intervals from 10,000 paired conversation resamples within length, seed 20261220, without adjustment for multiple comparisons. The weaker rotated wording control matched 56, 57, 54, 56 and 56 targets respectively.

The widest search improved visibility while losing detail. In the 500K group its selected reports contained enough wording for 346 matches if shown in full, up from 283. The actual packets fell from 252 to 246 of 503. Across 1,356 questions with measurable rubric terms, the average share of available terms recovered fell from 87.40% to 78.46%. The full-report count is a post-hoc diagnostic with extra text. The next test should reserve room for one complete supporting assertion before admitting another discussion, holding the initial reports and the total character budget fixed.

## What was tested

Use the [previous study's frozen inputs and scorer](../temporal-guided-events/methods.md), [window construction](../temporal-prewrite/methods.md), [BEAM versions and licensing](../beam-full/methods.md) and [BGE-M3 provenance](../beam-m3/methods.md). All 2,000 questions remain in both rubric versions. Three duration rubric edits did not change the reported totals. The cited-user measure excludes 289 questions with assistant citations and 267 with missing or unusable citations. Ordering uses all 200 questions. Strict matches require two terms and at least half the target terms within one visible assertion per required source for a citation alternative, with one-to-one assignment. Word agreement cannot certify meaning, event order or answer correctness. There was no reader, new embedding, grading or paid call.

[Ingestion and search](../../../scripts/ledger-first/session_gap.py) assign each dated discussion a nonoverlapping NornicDB temporal.epoch over report sequence numbers. A CONTAINS_OPENING edge connects each block to its discussion openings. Check the half-open bounds and the cutoff in Cypher. The calendar date describes the discussion. A person can report an earlier event or a future plan. A question with one recognized closed date interval ranks matching report dates first, unknown dates next and other dates last. Of 2,000 questions, 37 triggered this rule. A discussion date never confirms occurrence.

The missing-opening rule uses the best ranked member of each discussion to nominate its opening, even when another member was already shown. Prefer blocks with fewer selected reports within each round. This arm also extends the search beyond the original top 192 and clips windows to dated block boundaries. Its effect cannot be assigned exclusively to diversity. No labels or answer text enter ranking. The [scorer](../../../scripts/ledger-first/session_gap_score.py) checks the [sealed selections](seal.csv) before reading evaluation targets. The opening control reproduced the previous selections.

## Fictional reports

[Same synthetic observations](../temporal-agreement/routes-plan.md) · [Per report](police/observations.csv) · [Outcome](police/witness.csv) · [Minimum by cutoff](police/minimum.csv) · [Algorithm](../../../scripts/ledger-first/session_gap_police.py)

The separate vehicle identity test again identified 11 of 18 direct reports correctly at receipt and 15 after later observations. All seven and then three ambiguous cases were withheld. No wrong matches or conflicts. Exclude two relays. At cutoff 22, five reports were ambiguous. Knowing the third tag character for two reports would distinguish all four feasible identity assignments because some assignments change together. At cutoff 31 there were 180 histories and 12 assignments. Even knowing every exact minute would leave ambiguity. Reports r06, r19 and r20 each require their own observation. One correct third character per report would suffice under the fixture assumptions. These are hypothetical readings. The score stays 15/18.

Enumerate histories allowed by the stored constraints, collapse equivalent observation columns and try subsets in increasing size. Assume a complete candidate registry, accurate readings and the specified travel bounds. [Five Lean theorems](../../../evidence/identity/SessionGap.lean) establish block exclusion, cutoff exclusion, indistinguishability, necessity of a field when two histories differ only in one report's observations, and preservation under adding fields. The [trace checker](../../../evidence/identity/PrewriteMain.lean) checked 100 prior window traces and 10,000 decoded packets. These results do not prove extraction correctness or completeness of the modeled histories.

## Reproduction and sources

Run [replay-session-gap.sh](../../../scripts/ledger-first/replay-session-gap.sh) with SCRATCH_ROOT set to the prior private inputs, a clean [orneryd/NornicDB checkout](https://github.com/orneryd/NornicDB/tree/0a3ac8c898bf44101937263479975e502bdafe1d) and a fresh output directory as the two arguments. The probe uses isolated local databases, sealed assertion exports, stored blind ranks and vectors. Ranking runs in Python. This study does not exercise the PR's optional pair selector. Starting orneryd/hug-mun revision 5d4e3f220ac2efb5579628e6bd4fe69ec02899ce. Same Apple Silicon and Python dependencies as the prior study. Use Lean 4.23.0 with the system C compiler available to Go. Putting the complete Lean toolchain ahead of the system compiler broke the separate replay build on macOS.

Research motivation, accessed 20 December 2026. Jiale Han et al., [RAG Meets Temporal Graphs, v1, p. 3](https://arxiv.org/pdf/2510.13590v1#page=3), describe time-sensitive retrieval. Chenyu Zhou et al., [DynaKRAG, v4, pp. 2–3](https://arxiv.org/pdf/2607.06507v4#page=3), discuss deciding which evidence is missing. This experiment substitutes opening coverage for a learned assessment of sufficiency. Mohammad Tavakoli et al., [Beyond a Million Tokens, v2, p. 3](https://arxiv.org/pdf/2510.27246v2#page=3), distinguish event ordering from other tasks. No result here is an official BEAM score.
