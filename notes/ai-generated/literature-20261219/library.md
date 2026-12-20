# AI-generated methods · Searching the papers

Codex · 19 December 2026 · Private research library · Independent review pending

[Findings](README.md) · [Catalog](catalog.csv) · [Check results](probes.csv) · [Implementation at 19ccac2](https://github.com/orneryd/hug-mun/tree/19ccac26b8306a4e9a2540570d3b789e972fdd5d/scripts/literature)

## Coverage

The private index contains 27 PDFs spanning 634 pages, including two versions of Roynard’s work and the archived NornicDB PDF. All pages yielded text. The repository contains the metadata and scripts. No additional third-party PDFs, text, vectors, connection profiles or private addresses are published. Use the linked originals subject to their terms. Access date for this review is 19 December 2026. Some copies were retrieved for the earlier research collection and checked again locally.

The [archive manifest](../../../archive/nornicdb/sources.tsv) records the original draft versions. The checked NornicDB working copy of paper.md matched the stored paper-prior-main.md. The primary archived Markdown matched d6ff8296. The bibliography, related-work notes and PDF matched the local originals. The PDF credits NornicDB Project on the title page. The Markdown identifies TJ Sweet.

### Citation checks

- The numeric reference column follows the [draft](../../../archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper.md). Entries 1–4, 8 and 9 have paper copies. For 3 retain April and June separately. For 9 the [OpenReview record](https://openreview.net/forum?id=BZ5a1r-kVsf) required a browser check. The [reading copy](https://www.infinityexplorers.com/wp-content/uploads/2022/10/a_path_towards_autonomous_mach.pdf) identifies itself as version 0.9.2, 27 June 2022. Its bytes were not verified against the publisher.
- Entries 5 and 6 cite software. Related Mem0 and Zep papers are marked as companions. Entries 10 and 11 are a discussion and release notes. These four original references are outside the PDF collection.
- The exact title, author and year of entry 7, attributed to Y. Wang et al., could not be independently matched to a publication. No substitute was indexed. Locate a primary identifier before relying on it.
- The [BibTeX](../../../archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/references.bib) has a provisional Cheng title. See [Roynard v2, reference 7](https://arxiv.org/pdf/2604.11364v2#page=16), [Cheng et al., preprint p. 1](https://arxiv.org/pdf/2510.01395v1) and [published record](https://pubmed.ncbi.nlm.nih.gov/41886588/). The index uses the preprint. The study concerns user behavior and does not validate a database promotion policy. The [Anderson paper, abstract](https://memorycontrol.net/a2003.pdf) was accessible to the web reader but the file request returned HTTP 406. Anderson, Tulving and Ebbinghaus are outside the index.
- A future bibliography check should distinguish [BEAM’s authors](https://arxiv.org/pdf/2510.27246v2) from Roynard’s pilot when citing BEAM in §8. No manuscript changes were made.

## Retrieval

Use a dedicated database named `hugmunpapers`. Each `LiteraturePassage` holds the title, version, author, source link, PDF checksum, one-based PDF page, within-page passage number, text and explicit embedding. A named cosine index reads 1,024-dimensional BGE-M3 vectors. Managed generation was switched off for this database only. No BEAM conversations or reference answers were added. The BEAM paper itself is part of the literature.

The [extractor](../../../scripts/literature/embed.py) uses PyMuPDF 2.3 and Python 3.12.16, Unicode NFKC, joined line-break hyphenation and normalized whitespace. It splits within each page at up to 1,350 characters with about 90–155 characters of overlap. Each embedding input begins with the title. PDF extraction may scramble tables or columns. Check the rendered PDF before quoting a passage. The model service was configured for [BGE-M3 F16](https://huggingface.co/KimChen/bge-m3-GGUF/tree/1d5f94e02534e6de2d899e38e0dea302594be597) on an RTX 2080 Ti. Model revision comes from the deployment record. We did not rehash the weights.

The [client](../../../scripts/literature/library.py) sends an explicit query vector to NornicDB v1.5.5. The private Mac shortcut requests 100 candidates and displays the best passage per title, preferring the newer Roynard version for equal scores. Use the script without `--distinct` to compare versions or see repeated matches. A citation match is a lead. Similar passages from the same study add no independent support.

```cypher
CALL db.index.vector.queryNodes('hugmun_papers_bge_m3', 5, $v)
YIELD node, score
RETURN node.title, node.version, node.page, node.pdf, node.body, score
ORDER BY score DESC
```

## Checks and reproduction

The [diagnostic](../../../scripts/literature/check.py) read back all 2,114 unique IDs, page numbers, PDF digests, passage bodies and vector lengths. Running the loader again added zero records. In ten hand-selected searches the top five results shared 49 of 50 passage IDs with exhaustive NumPy 2.5.5 cosine calculations. The boundary match in the first search tied across two Roynard revisions on PDF page 5. All 50 score positions agreed within 0.00001 after converting the database scores with 2 × score − 1. This checks index behavior on these vectors. It measures neither relevance nor question-answer accuracy.

For a private reproduction, put the matching PDFs in a papers subdirectory of a private working directory, using catalog filenames. Use an empty dedicated database, a single writer, a private BGE-M3 embeddings endpoint and an HTTPS client profile with url and either token or user and password. Configure managed embeddings off for the destination. Use a fresh cache when changing weights. Run from the repository root.

```bash
python3 scripts/literature/embed.py "$PAPER_ROOT"
python3 scripts/literature/library.py load --root "$PAPER_ROOT" --profile "$PAPER_PROFILE"
python3 scripts/literature/library.py search --profile "$PAPER_PROFILE" --distinct "How do we preserve facts after a correction?"
python3 scripts/literature/check.py "$PAPER_ROOT" "$PAPER_PROFILE"
python3 -m unittest discover -s scripts/literature
```

Set PAPER_EMBED_URL to the full embeddings route. PAPER_PROFILE points to the private profile file. Database search uses the named index. The local command compares exhaustive cosine scores using the same embedding endpoint.
