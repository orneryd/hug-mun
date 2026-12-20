# Hug-Mun

Research on memory, evidence and corrections in [NornicDB](https://github.com/orneryd/NornicDB).

**When three reports repeat one observation, what should an agent still believe?** The examples trace a claim to its sources, replay what was known at a given time and identify decisions that need another look.

[Public research site and BEAM progress](https://hug-mun-architecture.corkyfern6.chatgpt.site/#beam) · [Interactive memory guide](https://hug-mun-architecture.corkyfern6.chatgpt.site/#lab)

## Read

| Material | Entry point |
| --- | --- |
| TJ Sweet, *Database-Native Persistence Semantics for Agent Memory* (workshop draft) | [Manuscript](archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper.md) · [Original PDF](archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper.pdf) |
| Supporting material | [Evaluation plan](archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/eval-plan.md) · [Related work](archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/related-work.md) · [BibTeX](archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/references.bib) |
| Formal models | [Lean proofs](archive/nornicdb/docs/research/formal/README.md) · [Parser comparison](archive/nornicdb/docs/research/formal/parser-comparison.md) |
| Provenance | [Original files and revisions](archive/README.md) · [Research sources](SOURCES.md) |
| AI-generated research notes | [Exploratory results and limitations](notes/ai-generated/README.md) |

## Run the evidence example

With Go 1.27.4 and a C compiler, run the following from the repository root. The first run downloads dependencies.

```sh
cd evidence
GOWORK=off go test -tags noui,nolocalllm -mod=readonly -count=1 ./attested -run TestProvenanceAndDependencies -v
```

The [seven Go packages](evidence/README.md) use synthetic fixtures. The source registry is trusted. [A counterexample](evidence/attested/resolve_test.go) shows how a bad registration can manufacture apparent agreement.

## Research lineage

[Michaël Roynard’s paper](https://arxiv.org/abs/2604.11364) distinguishes durable knowledge from episodic memory. His [typed-routing pilot](https://github.com/dutiona/papers-material/tree/ffa81056b0c52b2d46943da0326ee49d519fdc93) compares distinct stores. Hug-Mun independently explores related questions in one embedded database. The [source independence discussion](https://github.com/orneryd/NornicDB/issues/100#issuecomment-4296916032) motivates our example.

The manuscript and its original references are preserved separately from later experiments. Cite the specific revision you use. See the [research rules](AGENTS.md) before contributing.
