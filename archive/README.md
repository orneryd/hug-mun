# NornicDB source archive

Files under [nornicdb](nornicdb/) are unedited snapshots. [sources.tsv](nornicdb/sources.tsv) records the SHA-256, path and origin of each file. The archive preserves historical wording, references and limitations, including any discrepancies. The current executable module lives in [evidence](../evidence/README.md).

## Manuscript versions

| Source | Original text |
| --- | --- |
| [Public main at d6ff8296c](https://github.com/orneryd/NornicDB/tree/d6ff8296c48accf38407a7d4435673f09e9d8cf3/docs/research) | [Reading copy](nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper.md) |
| [Earlier main at b9092eb02](https://github.com/orneryd/NornicDB/tree/b9092eb026400f8ab5ed0d3428e17ad6838c5137/docs/research) | [Earlier text](nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper-prior-main.md) |
| [Develop at 16923aef7](https://github.com/orneryd/NornicDB/tree/16923aef778025fab3490f6a57549763b536f3d5/docs/research) | [Development text](nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper-develop.md) |

The PDF, bibliography, evaluation plan and related-work notes were identical across those revisions. The [PDF](nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper.pdf) is the original file. Later Markdown edits may differ from it. The archived [citation file](nornicdb/CITATION.cff) describes NornicDB.

## Scope

The archive includes all 26 files in the public main research tree, the source excerpts and reports linked by the manuscript and formal notes, and selected policy guides and tests. The [original parser build log](https://github.com/orneryd/NornicDB/blob/d6ff8296c48accf38407a7d4435673f09e9d8cf3/docs/performance/benchmarks/parser-scaling/go_test.log) remains upstream because it contains machine paths. Follow the manifest links for dependencies outside this selection. Archived implementation excerpts need the original repository to build.

[Release snapshot dcabe2225](https://github.com/orneryd/NornicDB/tree/dcabe2225b0a253e80e8c3489b4e96dc40a1c7ba/experiments/evidence) supplies the history, impact, support and visibility examples and two updated policy guides. Entries marked `local:` record the NornicDB research branch at 44576d61c2502e20adff96c7994bce30aa0dc752. Those originals are included here without implying a public upstream commit.

Run `python3 scripts/verify.py` at the repository root to verify local copies. With a NornicDB checkout containing the listed Git objects, add `--source /path/to/NornicDB` to compare every file against Git.
