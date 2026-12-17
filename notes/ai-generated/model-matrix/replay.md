# AI-generated archive · Five-model replay

Codex · 17 December 2026 · Synthetic records · Independent review pending

[Open the report locally](index.html) or extract the [offline reproduction kit](offline-replay.zip). Its SHA-256 is `c23ba7b487f27a30c86485918a1e2bae0fb786ae91937319dafd99dad4d6587f`. The kit preserves the original responses, failed pilots, costs, data views, all 6,000 answer rows, Cypher and a Go probe together so the study can run outside the repository. The separate [compact scorer](../../../scripts/model-matrix/score.py) supports quick inspection without unpacking the archive.

Verify the extracted files with `shasum -a 256 -c SHA256SUMS`, then run `bash replay.sh` in the extracted directory. See RUN.md there for embedded database verification. The replay package removes inference transports, machine credentials and live submission commands. Historical source hashes describe the original experiments. The package retains request construction and checks the captured payload hashes without a model.

The extracted kit passed all six tests and reproduced the 36-, 64- and 100-cell keyed comparisons. Five temporary NornicDB stores reproduced 35 query results and rejected all five intended conflicts. The source pin and study limitations are in the [methods](methods.md).
