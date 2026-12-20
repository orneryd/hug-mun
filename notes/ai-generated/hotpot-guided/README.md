# A graph link can keep two useful pages together. Can we trust the link?

AI-generated research · Codex · 20 December 2026 · Independent review pending

**Recommendation** — Keep joint ranking as an experiment. Keep the source text and the evidence check separate. Avoid using the extra title/body vote by default.

[Draft PR #2437](https://github.com/orneryd/NornicDB/pull/2437) · [Frozen plan](plan.md) · [Question scores](results/ranks.csv) · [Paired comparisons](results/ranks-comparisons.csv) · [Sentence diagnostics](results/diagnostic.txt) · [Reproduction](../../../scripts/hotpot-guided/replay.sh)

## How often did we keep both supporting pages?

400 fresh bridge questions from the [HotpotQA distractor development set](https://hotpotqa.github.io/). The task was to find supporting pages inside the supplied context. These numbers measure retrieval. They cannot establish answer accuracy or an official HotpotQA or BEAM score.

| Method | First two pages | First four pages |
|---|---:|---:|
| Ordinary hybrid search | 126 / 400 | 255 / 400 |
| Literal mentions, destination rank | 222 | 312 |
| Literal mentions, joint rank | 242 | 319 |
| Expanded mentions, destination rank | 228 | 313 |
| Uniform expanded linked pair, expectation | 189.1 | 307.5 |
| **Expanded mentions, joint rank** | **252** | **322** |
| Add title/body vote | 237 | 302 |
| Use joint pair only when sentence check passes | 195 | 292 |

All rows include ordinary results on abstention, as in the pilot. The **actual guided procedure** with expanded links and joint ranking returned 365 paths. It kept both gold pages in its first two rows 241 times and within four rows 304 times. Of the 35 no-path cases, ordinary search rescued 11 and 18 respectively. The fallback belongs to the application.

The main four-page comparison against literal destination ranking gained 14 questions and lost 4, or +2.5 percentage points (95% paired bootstrap interval +0.50 to +4.75). Against ordinary search it gained 67 and lost zero. Against choosing uniformly among eligible expanded paths the gain was +3.63 points (+1.37 to +5.89). Much of the benefit came from keeping a pair together at all.

**Which change mattered?** Scoring both ends on literal links contributed seven more four-page hits (+1.75 points, interval +0.50 to +3.25). The additional alias expansion contributed only three more (+0.75, −0.75 to +2.25). At two slots, joint rank and aliases together gained 30 over the literal destination baseline (+7.50 points, +4.00 to +11.00). Exploratory comparisons have no multiplicity adjustment.

## How the path breaks

1. Literal title matching built 1,359 links. Expanded matching built 1,600. A direct gold pair existed in 291 and 323 questions respectively.
2. Under expanded matching, 77 questions had no such direct link and five more fell outside the eight-bridge limit. Of 318 reachable gold pairs, joint scoring chose 241. For 77 it chose another pair. Widening alone could recover at most five more direct gold pairs on this split.
3. Of 365 proposed routes, one had no single-sentence witness, 78 lacked a source title anchor, and 119 lacked two distinct cues. The checker accepted 167 and correctly paired the pages for 129. For 110 the two chosen sentences were both labeled support. Only 70 covered every labeled sentence. All 70 included a normalized answer span. Answer text occurred in 115 of 167, so matching the answer alone would overstate support.
4. **Post-hoc** — 130 of 400 questions required more than two sentences. Adding one adjacent sentence per page (preceding when available, otherwise next) raised full coverage to 101 / 167. Using both entire selected pages covered 129. The sentence budget changed in this diagnostic, while the page budget did not.
5. Removing the selected witness invalidated that route every time, by construction. A harder post-hoc control removed all gold page pairs from the eligible choices without changing ranks. Wrong alternatives remained in 242 questions. The checker accepted 59, including 12 of 129 originally accepted correct pairs. A wrong pair means a disagreement with the dataset's annotated titles. Another valid explanation could exist.

For example, question `5ac3a7f75542993915413890` needed one sentence from *The Hearse* and two from *Joseph Cotten*. Keeping the previous sentence on the second page supplied the missing support. In `5a8a2d2155429930ff3c0cdc`, a link from *House of Many Ways* led to *Castle in the Air* when the annotated page was *Howl's Moving Castle*. More text from the wrong sequel cannot fix that choice.

### What should pass verification?

The [per-question scores](results/ranks.csv) separate two mistakes. The checker let 38 wrong pairs through and rejected 112 correct pairs. Of those 112, 76 lacked distinct question cues, 35 lacked a source title anchor and one lacked a witness. Rejecting fewer pairs without improving the evidence test could raise both correct and incorrect acceptances.

Among 129 accepted pairs on the right pages, 85 needed two annotated sentences and 44 needed more. The basic two-sentence selector covered 70 of the 85 and could never cover the other 44. The exploratory neighbor rule covered 76 of the 85 and 25 of the 44. [Question-level sentence counts](results/diagnostic.csv)

### Which sentences should a reader see?

[Exploratory plan](passage-plan.md) · [Selector](../../../scripts/hotpot-guided/passages.py) · [Results and prediction digest](results/passages.csv)

Freeze the same expanded joint paths. Keep all 400 questions, including the 35 with no path. Skip the earlier acceptance gate for this comparison. Count cases where **every annotated supporting sentence** appears within the allowance. All complete selections also contained a normalized answer span.

| Selector | One sentence per page | Up to two per page |
|---|---:|---:|
| Opening | 60 | 141 |
| Match remaining question terms across the pair | 113 | 176 |
| Also require the first sentence selected to mention the destination | 125 | 181 |

The mention rule beat openings by 73 wins to eight losses at two sentences (+16.25 percentage points, paired 95% interval +12.25 to +20.25). Most of the gain also appeared without the mention constraint. The rule had no eligible sentence for one routed pair. The larger allowance adds an adjacent sentence on each page. Length in tokens can differ. This measures what a reader could see. Selecting evidence on every eligible route cannot certify that it supports the answer. Compare selectors within each column. The 70 and 101 above came from a separate policy that only selected evidence on accepted paths.

**Next test** — Give each mention a predicate and its argument roles. Ask whether the destination fills the missing role in the question. Compare against flat search conditioned on the same bridge, including plausible wrong siblings and a no-answer option. The objective is to reduce false accepts on missing-link cases at matched correct-path coverage.

## Reproduce and interpret

- [Yang, Qi, Zhang et al., HotpotQA (2018)](https://hotpotqa.github.io/) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [pinned data](https://huggingface.co/datasets/hotpotqa/hotpot_qa/tree/1908d6afbbead072334abe2965f91bd2709910ab/distractor). Dataset-derived excerpts and annotations retain that license. The package contains IDs and measurements. Download inputs using [get.sh](../../../scripts/hotpot-guided/get.sh) and verify [hashes](../../../scripts/hotpot-guided/inputs.sha256). Accessed 20 December 2026.
- Filter bridge questions, then order by SHA-256 of ID. Positions 401–800 are disjoint from all 400 previous IDs. 396 contexts had ten pages, one had five, one six and two had two. No exclusions. One observation per question. Paired resampling uses 10,000 draws, seed 20261220. The intervals describe variation within this sample, with no correction for repeated topics.
- [Ingestion](../../../scripts/hotpot-guided/prepare.py) builds directed full-title mentions and adds diacritic and punctuation normalization plus parenthetical removal for aliases of at least four characters unique inside that question's supplied pages. This is a local ambiguity check and can be too optimistic on a global graph. Each edge retains sentence indices in the harness. No answer or support field enters ingestion, selection or checking.
- [Database trial](../../../scripts/hotpot-guided/main.go) uses [NornicDB at the PR commit](https://github.com/orneryd/NornicDB/blob/0a3ac8c898bf44101937263479975e502bdafe1d/pkg/cypher/guided_traversal.go) through the in-process Cypher executor. New in-memory namespaced store per question, read-scoped caller, disabled search cache, outgoing fixed-type links, one common synthetic validity day. No inference about event time. The supplied pages form the starting pool. The optional start edge is separately tested in the PR.
- [MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41), arm64 int8, 256 tokens per input, mean pooling and normalization. Both vector and lexical ranks appeared in 400/400. RRF k=60, equal weights, minimum similarity −1 and score floor zero. Width eight, pool 100, at most nine possible destinations per bridge here. The planned ceiling of 32 destinations was never reached. The procedure limits bridge count and candidate count, but scans matching adjacency lists. It does not cap edge reads at 32. No paid model, generative grader, learned weights or latency comparison.
- The primary offline index contains only the page vector, like the pilot. Named title/body vectors are available through projected storage. Indexing all three as in natural indexing changed the baseline to 243, literal destination to 305 and expanded joint to 309 at four slots. Its incremental gain of +1.0 point (−1.0 to +3.25) is uncertain. See [sensitivity](results/all-comparisons.csv).
- [Verification](../../../scripts/hotpot-guided/verify.py) checks source title term overlap, source witness and destination text against distinct remaining query terms. This heuristic allows overlap and word coincidences. It does not check logical entailment. A separate computation checked every non-field path and its ranking. Predictions were [hashed](results/sealed.sha256) before [scoring](../../../scripts/hotpot-guided/score.py). Repeating retrieval with the same vectors reproduced both files and all score CSVs exactly. [Additional diagnostics](../../../scripts/hotpot-guided/diagnose.py) use labels only after prediction.
- Separate [fictional police replay](results/police.csv), using [archived Hug-Mun observations](https://github.com/orneryd/hug-mun/tree/5defabe5909e3f35aa1cc3ee8b2bb34dc80e8dbc/notes/ai-generated/temporal-agreement) and the old route harness on the PR revision. All 40 time-specific decisions matched prior behavior. Excluding two relays leaves 18 cases. At receipt there were 10 correct, one wrong, six ambiguous, zero conflicts and one unknown. After later evidence there were 14 correct, zero wrong, two ambiguous, one conflict and one unknown. This checks prior temporal behavior independently, without new inference or the new question scorer.
- Research context, accessed 20 December 2026, includes Pavlíček, Kotyrba and Volná, [When Does Structure Earn Its Cost?, v1, pp. 32 and 39](https://arxiv.org/pdf/2612.21944v1#page=39), on keeping paths together and the competing bridge-conditioned flat search, and Pham Van, Nguyen, Kieu and Tran, [GRACE v2, p. 12](https://arxiv.org/pdf/2611.27350v2#page=12), on broken evidence. These preprints use different tasks. This is an independent adaptation of the comparisons.
- On Apple Silicon with Git, Go and uv, run `bash ../../../scripts/hotpot-guided/replay.sh /path/to/NornicDB /path/to/hug-mun /new/empty/path` from this folder. Use a clean NornicDB checkout at the PR head and a Hug-Mun clone containing the control revision. The last path must not already exist. The repository stores the harness, per-question diagnostics and prediction digests. The replay rebuilds predictions locally.

After the main replay, change to its output directory and run `venv/bin/python /path/to/hug-mun/scripts/hotpot-guided/passages.py`. Compare passages.csv against the [saved table](results/passages.csv). The first repository replay reproduced both prediction hashes but a mid-run shell edit interrupted the control step. A clean run from downloaded inputs reproduced both hashes, all six main score files and the separate passage table. The database test used Go 1.27.4. The control program checks the earlier harness independently.
