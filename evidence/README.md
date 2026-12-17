# Evidence handling with embedded NornicDB

This research example asks whether two reports trace back to independent observations, and what to reconsider when one report turns out to be a copy. Start with [the complete example](attested/resolve_test.go). It combines history, origin links, a support threshold and dependency checks.

## Try the example

Run these commands from the evidence directory with Go 1.27.4 and a C compiler. The module pins [NornicDB a9ac4314e](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda). It repeats the upstream Badger replacement because Go does not inherit replacements from dependencies. The build tags omit the UI and local language model.

```sh
GOWORK=off go test -tags noui,nolocalllm -mod=readonly -count=1 ./attested -run TestProvenanceAndDependencies -v
GOWORK=off go test -tags noui,nolocalllm -mod=readonly -count=1 ./...
GOWORK=off go test -tags noui,nolocalllm -mod=readonly -race -count=1 ./...
GOWORK=off go vet -tags noui,nolocalllm -mod=readonly ./...
```

## What is in this module?

- [history](history/README.md) records when a report applied and when it became known.
- [support](support/README.md) counts declared origins. [attested](attested/README.md) looks up source links from a trusted registry.
- [impact](impact/README.md) checks what should pause after a correction.
- [visibility](visibility/README.md) tests fading, reveal and explicit deletion separately.
- [recall](recall/README.md) compares retrieval paths. [timeline](timeline/README.md) selects passages with a shared budget.

The examples use synthetic fixtures. A single trusted writer supplies immutable identifiers. Bad source registration can manufacture apparent agreement. Conversation labels do not enforce permissions. This module does not include a natural language classifier, an event extractor, a production authorization policy or an answer generator.

## Research background

Michaël Roynard, [The Missing Knowledge Layer in Cognitive Architectures for AI Agents](https://arxiv.org/abs/2604.11364), 2026. His distinction between durable knowledge and episodic memory motivated the separate treatment of supersession and fading. His [typed-routing pilot](https://github.com/dutiona/papers-material/tree/ffa81056b0c52b2d46943da0326ee49d519fdc93) compares different stores. This independent Go example explores related questions using one embedded database. It does not reproduce the full pilot.

The [source independence discussion](https://github.com/orneryd/NornicDB/issues/100#issuecomment-4296916032) and [Li et al., A Benchmark and Diagnostic Study of Epistemic Admission in Shared Agent Memory](https://arxiv.org/abs/2609.30813) motivate checking downstream effects after a correction. The exploratory retrieval figures in the timeline notes use [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM). They measure source coverage. This source package excludes benchmark conversations, reference answers, external model weights, pilot scripts and derived keyword lists.

## License

Adapted from the [archived NornicDB examples](../archive/nornicdb/experiments/evidence/). See [the original MIT notice](LICENSE.md).
