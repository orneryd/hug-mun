# AI-generated replication note · Release branch update

Codex · 19 December 2026 · Local reranker replay · Independent review pending

**All eight [result files](results/) matched byte for byte** after rebuilding the native search experiment on the [new release base](https://github.com/orneryd/NornicDB/commit/0c3099b9378c886e12ce375a9bdc92cfdc366f1d). This checks repeatability on the same data only.

| NornicDB release/v1.5.6 base | Local integrated evidence commit |
| --- | --- |
| 6cacad7d26c8d1a49dd6a00b966c58be6383f14a | f0cbcba91a9130f79417eb69dda616703cdbf066 |
| 0c3099b9378c886e12ce375a9bdc92cfdc366f1d | 5a7aa4515ecc3bbd43dce1528bb808593ad642ab |

The [release changes](https://github.com/orneryd/NornicDB/compare/6cacad7d26c8d1a49dd6a00b966c58be6383f14a...0c3099b9378c886e12ce375a9bdc92cfdc366f1d) left the search implementation and the [runner](../../../scripts/ledger-first/native-attention.patch) unchanged. Using Hug-Mun 4fa0db0ae7771c0d49678a270efd65a143c57494, repeat the [replay commands](README.md) with the rebuilt executable instead of the symlink. Keep the original import weights, cached fields, budgets and scoring inputs fixed. The new run does not test MCP or repeat ingestion.

```sh
cd "$INTEGRATED_CHECKOUT"
go build -mod=readonly -tags noui,nolocalllm -o "$TRIAL/native" ./experiments/evidence/attention
go test -count=1 -tags noui,nolocalllm -cover ./experiments/evidence/...
go test -count=1 -race -tags noui,nolocalllm ./experiments/evidence/...
go vet -tags noui,nolocalllm ./experiments/evidence/...
```

All eight evidence packages passed those focused checks. The attention runner had 91.9% statement coverage. Six Python tests and the existing Lean gate file passed. Neither the gate proofs nor this replay establish correct temporal interpretation. Full release verification was outside the scope of the new build.
