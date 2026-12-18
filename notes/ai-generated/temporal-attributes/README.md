# AI-generated study · Can missing evidence stay separate from a contradiction?

Codex · 18 December 2026 · Exploratory development results · Independent review pending

**The rule passed the controlled test. The BEAM score stayed flat.** The importer now keeps an uncertain link available for later evidence and blocks links with incompatible known values. Lean checked that policy given the supplied attributes. The importer can still misunderstand a sentence.

## One example

A study plan mentions chapter 15, section 15.2. Another mentions section 15.3. The old splitter dropped both section numbers. Restoring the qualifiers changed that pair from provisional to blocked. A second pair with matching sections remained provisional because “this week” has no reliable calendar anchor. See [10M-04, premise IDs 982 and 993 against report 1000](links.csv).

## Controlled results

The [18 new examples](transfer.csv) were written before implementation and used during development. They have four intended matches, six cases with insufficient evidence and eight incompatible pairs.

| Decision rule | True matches accepted | Other pairs wrongly accepted |
|---|---:|---:|
| Previous exact comparison | 1/4 | 2/14 |
| Separate fields, clipped text | 4/4 | 4/14 |
| Separate fields, adjacent qualifiers retained | 4/4 | 0/14 |

The last rule also distinguished all six provisional cases from all eight blocked cases. The previous rule had accepted an unresolved relative week and a missing date. The new rule recovers numbered objects and permits one-sided optional notes. These changes occur together. The comparison between the last two rows isolates the span change.

On the [20 earlier examples](controls.csv), deterministic verification stayed at 6/8 positive matches and 0/12 false acceptances. Requiring the prior Luna vote left 3/8 positives. All examples are synthetic. Independent evaluation is still needed.

## BEAM results

Of 2,042 frozen conversation pairs, 1,870 were blocked, 172 remained provisional and zero qualified for verification. Restoring qualifiers moved eight pairs from provisional to blocked, including two of Luna’s 19 proposals. These are decisions by the rule. BEAM provides no gold identity labels for these pairs.

| Temporal mock credit out of 200 | Original | Corrected v1 |
|---|---:|---:|
| Combined search | 130 | 130.5 |
| Previous split reader | **133** | **133.5** |
| New deterministic rule | **133** | **133.5** |
| New rule with Luna agreement | **133** | **133.5** |

The 16,000-character budget and all experimental reader inputs matched the previous split exactly. [Scores](reader.csv) reuse cached Luna answers and local Gemma mock judgments. No new model calls or official submission.

## Why the scores stayed flat

[Source overlap](reach-summary.csv) exposed a mismatch between the experiment and the task. On 195 questions with usable source mappings, only 11 had even one cited turn in the candidate pairs. Six retained one after the relevance and packing checks. None of Luna’s proposals contained a cited turn for those questions. A cited turn is a proxy, and other passages could also answer a question.

**Next experiment.** Retrieve the two events asked about separately, then look for corroboration of each event. Measure whether both endpoints are present before asking the reader to calculate elapsed time. Keep uncertain identity links searchable and out of date arithmetic.

[Methods and proofs](methods.md) · [Frozen comparison](protocol.md) · [Post hoc diagnostics](exposure-plan.md) · [Earlier study](../temporal-semantic/README.md)
