# AI-generated study · Can a separate report verify an implied event?

Codex · 18 December 2026 · Exploratory on previously inspected BEAM data · Independent review pending

**Keep broad search and the previous reader.** A question like “When did I get my bike back?” assumes a return. A separate report could confirm the return without settling the date. Our first rule found four apparent confirmations relevant to the test. Review rejected all four. After tightening the rule, zero confirmations reached the reader. The effect of a valid confirmation remains unknown.

## Results

[Local mock credit](reader.csv) out of 200 temporal questions from 100 conversations. Each answer used at most 16,000 evidence characters. The corrected column applies a [local scoring overlay](../temporal-coverage/README.md) to the same answers. No official BEAM submission.

| Reader condition | Original | Corrected v1 |
|---|---:|---:|
| Combined search | 130 | 130.5 |
| Strict fields | 129 | 129.5 |
| Previous report/request split | **133** | **133.5** |
| Initial hints alone | 128 | 128.5 |
| Initial hints with one or two required reports | 128.5 | 129 |
| Revised hints with any support threshold, including no promotion | 128.5 | 129 |

The initial promotion gain was **0.5 point on one false match**. A request for help was treated as a completed event. Both revisions gave byte-identical evidence across their own support thresholds. With final hints versus the previous split, 3 scores rose, 7 fell and 190 stayed equal. The difference was −2.25 percentage points, with a paired 95% interval of −4.75 to 0 on the original rubric. This comparison includes extra instructions and possible clipping. [Paired results](paired-reader.csv) · [Changed inputs](deltas.csv) · [All 22 earlier diagnostic questions](panel.csv).

[Associative retrieval](search.csv) retained the strict-field suggestions by design. The correct source pair appeared first in 59/195 and in the first three in 75/195, versus 15 and 24 for the previous split ranking. These are separate candidate lists kept for search. They were not shown as ranked lists to the answer model. Changing the stored ranking alone provides no evidence of better answers.

## What to test next

Freeze a separate set of independently reviewed examples with genuine paraphrases, repeated requests, denials and similar events involving different objects. First measure how many true links the importer finds and how many promoted links are wrong. Then compare labels on identical evidence for the verified cases. Keep BEAM untouched as a separate check. The current evidence points to event identification during ingestion. It gives no reason to change the database.

[Methods, failures, proofs and replay](methods.md) · [Protocol](protocol.md) · [Amendment](amendment.md) · [Earlier split experiment](../temporal-requests/README.md)
