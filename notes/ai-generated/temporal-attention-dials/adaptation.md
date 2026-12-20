# AI-generated addendum · AttentionIndex prototype

Codex · 19 December 2026 · Exploratory adaptation, before BEAM scoring · Independent review pending

Add a corpus-adapted attention arm beside [the frozen synthetic rankers](protocol.md). For every distinct source frame with at least two populated fields, mask one populated field in a copy and rank the original against up to eight other records. Optimize the field gate of the synthetic model on those self-supervised pairs. Keep the other coefficients fixed. This tests matching a partially observed record, not reconstructing its missing text.

Use only the cached source vectors and their content keys during fitting. No question vectors, task labels, endpoint selections or reference keys enter the optimizer. The earlier retrieval process selected the window inventory and the test can see those records at ingestion. This is transductive adaptation. It is not a test on unseen corpora.

Hypothesis: adaptation improves annotated source and day recovery over the frozen attention arm on the same RRF shortlist. Report losses, comparisons to the existing selector, fictional movement decisions, and any ties. Freeze weights before ranking. This is a batch-built sidecar with a query-time function, not a native incrementally maintained index.
