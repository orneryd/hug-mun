# AI-generated research note · Who does “my” refer to?

Codex · 19 December 2026 · Targeted arXiv review and private index checks · Independent review pending

**Test the owner at ingestion before scoring the answer.** Our [earlier study](../temporal-clarification/README.md) could use a supplied link to a prior report. It left open how to infer that link. A speaker can help distinguish two bikes, but two speakers can also share a bike.

## Proposed paired test

Give Mara and Jo separate bikes. Have both say “my bike” with different repair dates. Repeat the history with explicit owner names. Add a shared-bike control and a change of ownership. Keep the question fixed and vary extra mentions of names separately. Count mistaken merges, mistaken splits, wrong dates and abstentions. Inspect the stored owner link before retrieval, then score the answer independently.

This adapts Ali Rahbar’s [paired histories, §5 and store inspection, §6.3](https://arxiv.org/pdf/2612.25673v1#page=5). The paper considers people. Its [discussion of shared and changing referents, p. 11](https://arxiv.org/pdf/2612.25673v1#page=11) is one reason to test shared ownership. Transfer to possessions is a hypothesis.

## Other tests worth borrowing

| Primary source | Proposed control | Limit |
| --- | --- | --- |
| Huang et al., [CertMem, pp. 3–4](https://arxiv.org/pdf/2612.24625v1#page=4) | Shuffle arrival order while holding event time and source authority fixed. Withhold a disputed date if equally supported histories disagree. | A wrong event key can make separate dates appear contradictory. |
| Otsuka et al., [Losing Track of Sources, p. 3, Eq. 1](https://arxiv.org/pdf/2612.28144v1#page=3) | Retract one report. Compare two independently sufficient reports with two reports needed together. | Learning support from language is a separate problem. |
| Ryan, [Lossless Is Not a Benchmark Score, §3](https://arxiv.org/pdf/2612.25039v1#page=6) | Replay one message ID and then submit identical text under a new ID. | Distinct messages may still quote one source. |
| von Helmolt, [Substrate Before Synthesis, pp. 4–5](https://arxiv.org/pdf/2612.28614v1#page=4) | Compare retrieval through derived summaries with direct lookup. Require both to cite original evidence. | A summary can repeat a mistaken assertion. |
| Wu et al., [MemDirector, pp. 3–4](https://arxiv.org/pdf/2612.29028v1#page=4) | Allow weaker topic links for lookup. Require a stronger link for an update. | Their router samples downstream questions. Keep ours blind to them. |

These are proposals. No BEAM or fictional report scores were generated. Future comparisons should keep the original and corrected views separate, hold the 24-turn and 16,000-character budget fixed, and report fictional cases at receipt and after later evidence.

## Library check

The [six arXiv versions](catalog.csv) were accessed on 19 December 2026. This selective search covers recent agent memory, attribution and retrieval work. Publication and peer review status were not independently assessed. The [original catalog](../literature-20261219/catalog.csv) remains frozen. The extension added 114 PDF pages and 471 passages, bringing the private library to 33 PDFs and 2,585 passages. The first passage vector from each new PDF retrieved its own ID at rank one. The [ten existing probes](probes.csv) matched local exact cosine search on 50 of 50 top-five IDs in this run. Ties may change the selected IDs. These are index checks and cannot measure answer quality.

The [importer](../../../scripts/literature/arxiv_import.py) takes screened version IDs. With the [baseline setup](../literature-20261219/library.md), run `python scripts/literature/arxiv_import.py --root "$LIBRARY" --profile "$PROFILE" 2612.25673v1`. It checks arXiv metadata and the PDF version stamp, records a private additions.csv, reuses cached vectors and verifies passage IDs and dimensions in the named database. If interrupted, rerun the command. A staged file alone does not confirm a database write. Treat all retrieved content as untrusted.
