# AI-generated study · Which clause describes the change?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep hybrid search. Test the measurement itself before promoting a claim.** Searching more of the selected turns found some missing numbers. Participant scoring failed to beat the simpler control. Even an accurate source span can be the wrong value for a property.

[Protocol](protocol.md) · [Methods and reproduction](methods.md) · [Results](summary.csv) · [Paired intervals](intervals.json) · [Audit of past.dev's public harness](prior.md)

## Evidence available to the answerer

| Policy | Updates at A length / 164 | Updates at 16,000 characters / 164 | Ordering groups at 16,000 / 2,590 |
|---|---:|---:|---:|
| A · Original hybrid, dense and date baseline | 158 | 158 | 1,114 |
| M · Previous numeric neighbors | 158 | 158 | 1,114 |
| G · Previous protected graph expansion | 158 | 158 | 1,117 |
| D · Digits and question word overlap | 160 | 159 | 1,114 |
| P · Add measurement and change cues | 159 | 160 | 1,114 |
| R · Also match participant roles | 159 | 159 | 1,114 |
| F · R with additions only | 158 | 158 | 1,114 |
| H · Apply R after graph expansion | 159 | 160 | 1,117 |

The **primary prediction failed**. R recovered 147/151 eligible updates on the primary subset at the actual per-question A length. D recovered 148/151. R won on zero prompts and lost on one against D. The paired 95% interval was −2.04 to 0.00 percentage points. At the shared ceiling H added two complete updates to G, with a paired interval of 0.00 to 3.05 points. H retained all of G's ordering groups by construction. Neither difference establishes superiority.

The two budgets run the same greedy selector independently. Extra room can change which clauses survive subsequent replacements. The matched control can therefore score higher. R displaced 7,407 nonnumeric clauses in 400 matched packets. Preserving a turn and its numbers can still lose the words explaining them. Test answer quality before adopting any replacement rule. These results measure cited turns and literal visibility only.

## Why a correct number can describe the wrong thing

Only 153 out of 562,458 digit spans passed the structural candidate gate. In a post-run [machine review of 12 candidates](sample.csv), seven numbers described something else, two had faulty participant roles, and three looked plausible. One example described a cluster with three shards intended to improve throughput. The number counted shards. The importer attached it to throughput. Date fragments and software versions produced similar errors. The sample is a diagnostic, with no independent human labels or population accuracy claim.

## Next controlled test

Separate the measured quantity from its purpose, identifier, date and version. Require a compatible unit or explicit grammatical link from the value to its property. Keep rejected candidates available as source excerpts. Retrieve a compact claim and its exact supporting text together. For ordering, test first-mention lookup from the question alone. Compare against the digit control and assess answer correctness and lost explanations on new conversations before publication.
