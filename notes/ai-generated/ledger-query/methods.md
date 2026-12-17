# AI-generated methods · Query preparation

Codex · 17 December 2026 · Exploratory replay · Independent review pending

[Registered comparison](protocol.md) · [Secondary plan](refinement.md) · [Parent study, data and mock](../ledger-first/methods.md) · [Reproduction](reproduce.md)

## Engine control

[Release head e50767a95](https://github.com/orneryd/NornicDB/commit/e50767a95f96db85a4536309974d0d62d243c6d6) was fetched and archived separately from the active checkout before the term experiment. It was 20 commits ahead of [107565b9](https://github.com/orneryd/NornicDB/compare/107565b9c99006d86f0f89094585d97872577d6a...e50767a95f96db85a4536309974d0d62d243c6d6). Inputs were frozen across release changes. The previous hybrid arm reuses previously generated evidence. No embeddings were regenerated.

[Per-store hashes](datasets.csv) · [Differences](release-diff.csv) · [Equal-score fixture](ties.json) · [Comparison code](../../../scripts/ledger-first/baseline.py)

The release replay completed 2,000 reads at each depth. Six 96-row reads and zero 24-row reads differed, all outside the two selected families. On the original build, six 96-row reads already differed after a rebuild. See the [tie explanation](../ledger-first/methods.md). Identical controls and selected-family tables are linked once. [Structured controls](../ledger-first/structured.json), [coverage](../ledger-first/coverage.csv) and [mock](../ledger-first/mock.csv) matched the original byte for byte. All 64 local reader inputs were identical, so no additional answers or grades were generated.

## Query interventions

The [experiment](../../../scripts/ledger-first/query_trial.py) creates one fresh store per conversation per pass. Each pass shares a single index across all conditions for that conversation. The parser emits a plain question string per case. [Independent replay](../../../scripts/ledger-first/verify_queries.py) checks that entity recognition has not altered the control. Identical strings share a single database read. An empty query produces zero rows. All queries use the same capped [Cypher template](../../../scripts/ledger-first/timeline.cypher). No gold signal enters the worker. The [offline evaluator](../../../scripts/ledger-first/query_audit.py) joins results to the question classes and source labels after retrieval.

- The control keeps unique alphabetic non-stopword lemmas with noun, proper noun, verb, adjective or number tags. It drops digits, mixed identifiers and many punctuation-bearing words.
- The first pass adds alphanumeric pieces of names, calendar expressions or numbers separately and jointly. Families overlap. All caps proved unreliable as a name signal. The [second pass](refinement.md) tightens that condition and filters short numbers. Dates are unchanged. Splitting punctuation can lose exact decimal, date and identifier identity.
- Word senses come from Princeton University’s [WordNet 3.0](https://wordnet.princeton.edu/license-and-commercial-use), [NLTK archive at 550b6625](https://github.com/nltk/nltk_data/blob/550b6625bcef1f2abff2ff770a5a0d272c9c6b2a/packages/corpora/wordnet.zip), SHA-256 cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59. Accessed 17 December 2026. For each eligible noun, verb or adjective use the first other alphabetic word of length at least three from the first indexed sense. Append at most four words. No contextual sense resolution. In the second pass require a vocabulary gap in that conversation. This is one expansion strategy.
- The [synthetic controls](path.json) check direct literal retrieval separately from whole queries. Word overlap in the audit uses lowercased alphanumeric pieces. It approximates the index vocabulary. It cannot establish how the database tokenizes, ranks or matches partial strings.
- The exploratory gap count covers distinct cited user positions per question with zero token overlap between the original nonempty control and the raw turn. It measures lexical mismatch. A hit can be a partial match. Multiple cited positions can refer to a single event.

## Interpretation

The original comparison uses [valid ordering groups](../ledger-first/methods.md), paired within question. Secondary metrics are whole questions with all groups reached and presence of an updated source. Confidence intervals follow the [parent study](../ledger-first/README.md) with [conversation-level resampling](../../../scripts/ledger-first/summary_ledger.py). No multiple-comparison correction. Data were previously seen. This is retrieval evidence. No answer generation was run on a changed query variant. No deployment or speed conclusion.
