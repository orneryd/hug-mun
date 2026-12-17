# AI-generated study · Can we keep the evidence without inventing a cause?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Yes for the two known mistakes.** Both pairs remained retrievable together. Neither received a causal edge. The four-relation graph matched the previous retrieval scores. Ordering did not improve.

[Design](protocol.md) · [Methods and sources](methods.md) · [Lean proofs](../../../evidence/identity/Relations.lean) · [Previous experiment](../chain-context/README.md)

## The example that exposed the issue

In 500K-08, question 10 (zero-based), a user reported studying six hours and scoring 90%. Both numbers were needed. Previously, a causal link brought the score into the evidence. This time the [stored pair](links.csv) 09200c4 had only CO_MORBID. The same happened to pair cfd4ee, a problem count alongside lower average error.

| Relation | Meaning in this experiment | Example |
|---|---|---|
| CO_MORBID | Adjacent observations in one report | Study time and quiz score |
| PRECEDES | Reported earlier event | Sent a file, then closed the laptop |
| RESULTED_IN | Reported outcome | Tried a repair and it failed |
| CAUSED | Explicit attribution by the speaker | A reset reportedly caused an outage |

CO_MORBID is local shorthand for co-reporting. It does not establish a shared entity, simultaneous events or medical comorbidity. A pair may carry several independent edges. None authorizes a change to trusted state.

## BEAM evidence

| With earlier-action lookup | Cited groups | Updates with required numbers |
|---|---:|---:|
| [Earlier action lookup alone](../dual/README.md) | 947/2,590 | 143/164 |
| [Previous Qwen context](../chain-context/README.md) | 947 | 144 |
| Three directed kinds only | 947 | 143 |
| CO_MORBID only | 947 | 144 |
| All four | 947 | 144 |
| All four plus extra directed links from the broad scan | 947 | 144 |

[All 400 questions](coverage.csv) · [32 individually capped questions](capped.csv) · [Intervals](intervals.json). Without earlier-action lookup each new strategy found 937 cited groups. The four kinds together changed 114 of 400 packets with history and three of 32 capped packets. The primary subset matched at 879/2,311 and 134/151. No answers were generated or graded. Retrieval ties cannot establish answer quality.

## What the split fixed and missed

* Of 699 matched pairs, the [new policy](inventory.json) assigned 699 co-report edges, two order edges, 21 outcomes and three causal claims. Of the previous 16 causal suggestions, 14 became co-report only. The two retained suggestions had identical wording. The third new causal claim came from another pair.
* This reduced unsupported claims in the two known cases. It also lost plausible attributions phrased as an action reducing or improving something. Three rejected failure reports repeated a code-containing example. The broad uncertainty filter treats inline code as a reason to abstain.
* Scanning [643,109 adjacent pairs](stores.csv) screened in another 3,064 candidates. Across both sets, the rules found 51 ordering, 49 outcome and 42 causal edges. In the [spot check](review.csv), six of eight order claims looked supported, six of eight outcomes looked supported and five of eight causes looked clear. Mathematical deductions looked like event sequences. An ordinary activity using the word “worked” looked like success. Three causal attributions were ambiguous. These are small machine-reviewed samples.
* The [14 new proofs](axioms.txt) establish conditions on the supplied evidence. They cannot tell whether the speaker meant an event, a logical deduction or a hypothesis.

**Recommendation.** Keep co-reporting available as a retrieval path. Preserve the stronger labels as provisional claims with separate evidence. The next ordering test should connect distinct reports using supported event times and identity. A same-turn link can retrieve another sentence but cannot introduce an earlier report on its own.
