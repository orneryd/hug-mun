# AI-generated study · Does chronological evidence help on BEAM updates?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Showing when reports arrived helped on the two shorter sets. Picking only the latest plausible report hurt on every set.** A recent message can discuss a different attribute. The synthetic study supplied clean object identities and dates. Real retrieval still has to find the right track.

## Newest is not enough

Qwen 3.5 9B selected one source. A hit means its selected message is listed as an update. Here the denominator excludes unusable labels. This is a diagnostic and uses different scoring from the [full suite](../beam-full/protocol.md).

| Split | Eligible | Updated source retrieved | Rank order | Turn order | One database choice |
|---|---:|---:|---:|---:|---:|
| 500K | 66/70 | 51/66 | 32/66 | 38/66 | 21/66 |
| 1M | 64/70 | 48/64 | 35/64 | 39/64 | 14/64 |
| 10M | 20/20 | 16/20 | 12/20 | 12/20 | 3/20 |

Across 150 eligible questions, the top six missed 35 updated sources. With all six in turn order the reader missed 26 of the remaining 115. The database selected the most recent among the first three search results, with one question-scoped interval chain. That choice discarded too much evidence. It does not test a ledger with accurate entity and property assignment. The six-hit comparisons change both order and the presence of turn numbers. This design does not isolate either effect.

Turn order gained eight and lost two on 500K, gained seven and lost three on 1M, and gained one and lost one on 10M. Paired 95% descriptive bootstrap intervals were 0 to 18.18, −3.08 to 15.87 and −15 to 15 percentage points respectively. Nine questions lacked usable labels and one had an ambiguous ID. Original and updated references can coincide. The [summary](update.json) includes the distinct-ID sensitivity.

| Numeric references | Rank order | Turn order | One database choice |
|---|---:|---:|---:|
| 500K | 26/66 | 33/66 | 18/66 |
| 1M | 30/68 | 35/68 | 13/68 |
| 10M | 8/20 | 10/20 | 2/20 |

This exact set comparison ignores units, sign, number roles, multiplicity and explanations. The primary parser removes thousands commas, which can merge adjacent answers. A split-at-every-comma sensitivity is reported. Per-question aliases preserve equality of number sets without republishing answer text.

## How to check

See the [initial design](protocol.md), [10M transfer](transfer.md), [database condition](point.md) and [all 160 paired observations](all.csv). The ten 10M conversations are a separate transfer across this study, not a guarantee of unseen training data. Earlier work used the 500K and 1M conversations. Qwen received only question text and excerpts. Occurrence labels A–F preserve search rank. The 480 local requests ran on the Mac configuration and checksum in the [five-model study](../model-matrix/methods.md), Python 3.12.16, SQLite 3.53.1 and PyArrow 26.0.1. Inputs come from [Tavakoli et al., BEAM](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data) and [BEAM-10M](https://huggingface.co/datasets/Mohammadta/BEAM-10M/tree/9b2096193fe74e2837e4713e483351e19817773c/data), under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Derived dataset records here carry that license. The source hashes are in run.py and ten.py.

Run `python3 scripts/update-choice/score.py notes/ai-generated/update-choice/all.csv` to replay the reported comparisons. Run database.py with that CSV and the absolute path of the probe built from the [offline kit](../model-matrix/replay.md). It checks ranking and the latest interval in each nonempty track. The probe returned 284 latest and 223 rank-A rows, including separate update-cue tracks. The full request hashes also match the 280 original inputs after the shared reader refactor. See pre.sha at 0898321 and transfer.sha at 1b85cde. The 10M flattening follows nested plan and batch order. The independent [published-run audit](published.md) uses no inference.

Next test whether extracted entity, attribute and scope match before creating a revision. Retain alternative candidates when that match cannot be established.
