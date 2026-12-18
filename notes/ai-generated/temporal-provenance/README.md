# AI-generated study · Who actually observed it?

Codex · 18 December 2026 · Synthetic development histories and exposed BEAM temporal questions · Independent review pending

**Knowing who “I” refers to helped on simulated corrections. It gave no answer gain on BEAM.** The source-aware parser retained three of five supported conclusions in the 40 examples and made no unsafe retentions. Our first version failed to resolve every transfer case built from BEAM text.

[Methods, sources and replay](methods.md) · [Frozen protocol](protocol.md) · [Previous support experiment](../temporal-support/README.md)

## What changed

Consider “Mara observed that I picked up my bike.” The person who picked it up is the narrator. In “Mara said, ‘I picked up my bike,’” the rider is Mara. Matching these claims by words alone can link two different events.

We now distinguish the person speaking from the observer and the person described. A quotation can point back to its source. A summary cannot create a witness. A withdrawal needs one matching earlier observation by the same source. When the source is uncertain we withhold automatic reuse.

## 40 authored examples

| Policy after withdrawal | Valid conclusions kept, of 5 | Unsafe retentions, of 35 |
|---|---:|---:|
| Treat everyone as one source | 0 | 0 |
| Trust matching words in a different turn | 4 | 27 |
| Resolve sources and claims | 3 | 0 |

[Predictions](controls.csv) · [Totals](control-scores.csv). The parser recognized the message type in 37/40 cases. It applied both intended withdrawals and made no unintended edits. It missed independent evidence when the writer switched from “bike” to “bicycle” or described seeing something firsthand with unusual phrasing. It also misclassified a summary and an indirect correction. These are development results on examples authored by the implementer.

## Against the original conversations

| Local grading, 200 temporal questions | Prior | Attribution | With speaker binding |
|---|---:|---:|---:|
| Original BEAM | 133 | 133 | 133 |
| Local corrected-v1 | 133.5 | 133.5 | 133.5 |

[Attribution results](scores.csv) · [Speaker results](speaker-scores.csv) · [Ingestion](speaker-ingest-v2.csv) · [Selected assertions](speaker-selected.csv)

The parser scanned 727,199 spans across 100 histories. It found 22 sentence contexts with observation cues, 3,288 with quotation cues, 73 with summary cues and 1,188 with reporting cues. These are heuristic classifications. Only one observation qualified for a new source record. No independent pair or eligible withdrawal was found.

All 29 retrieved endpoints were first-person activity reports. No correction affected a scored answer. The evidence budget remained 16,000 characters. Identical predictions reused the previous local grades. The three local rubric edits change scoring only.

## Separate tests using real snippets and invented speakers

[Original attempt](transfer.csv) · [Speaker binding](speaker-transfer.csv) · [Attribution diagnostic](attribution.csv)

Each of 29 selected snippets appeared in seven scripted histories.

| Decision | Initial parser | With speaker binding |
|---|---:|---:|
| Outer message type correct | 203/203 | 203/203 |
| Independent evidence retained | 0/29 | 16/29 |
| Correctly targeted withdrawals | 0/29 | 16/29 |
| Histories unresolved | 203/203 | 107/203 |
| Unsafe retentions | 0/174 | 0/174 |

A withheld answer counts as safe even if the system never found the original observation. This is why correct message types alone tell us little about how well the system understood the evidence.

The original first-person quotations and summaries produced zero source links. In a further diagnostic, replacing singular first-person references with an explicit participant name linked 16/29 quotations and 16/29 summaries to the correct earlier record. No links formed in 116 wrong-author or ambiguous cases. This manipulation supplied the participant identity. It did not test automatic name discovery.

## Next test

Freeze new examples where an action has multiple participants or several clauses. Track who did what separately from who reported it. Five of the 13 remaining misses contained “and”, two used “we” and six contained another unresolved reference. Measure incorrect merges and withdrawals alongside recovered evidence. The revised rules need independent annotation before deployment.
