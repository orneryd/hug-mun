# Research sources

The [original BibTeX](archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/references.bib) and [expanded notes](archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/related-work.md) belong to the manuscript. This supplementary reading list records works consulted for later research through 22 December 2026. Inclusion does not imply that a work cites or evaluates NornicDB.

## Primary record

- TJ Sweet, [Database-Native Persistence Semantics for Agent Memory](https://github.com/orneryd/NornicDB/blob/d6ff8296c48accf38407a7d4435673f09e9d8cf3/docs/research/papers/persistence-semantics-nornicdb/paper.md), May 2026 workshop draft. [File-level provenance](archive/nornicdb/sources.tsv).
- Michaël Roynard, *The Missing Knowledge Layer in Cognitive Architectures for AI Agents*. [April version](https://arxiv.org/abs/2604.11364v1) · [June version](https://arxiv.org/abs/2604.11364v2) · [NornicDB discussion, April 22](https://github.com/orneryd/NornicDB/issues/100#issuecomment-4296916032).
- Roynard, [BEAM pilot](https://github.com/dutiona/papers-material/tree/ffa81056b0c52b2d46943da0326ee49d519fdc93), especially [retrieve_typed](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/router.py) and [retrieve_temporal](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/me_store.py). See the [knowledge-base](https://github.com/dutiona/knowledge-base/tree/cde29e21015eabaf10ae46963444678dc4836f02) and [memory-engine](https://github.com/dutiona/memory-engine/tree/74d76dc38d18f1a65f387c88e1bc0bbcc856f1c5) repositories and [follow-up discussion](https://github.com/dutiona/memory-engine/issues/954#issuecomment-4893930980).
- Syed Muntasir Mamun, [A Critical Anatomical Review, vol. I](https://zenodo.org/records/22991883), pp. 5, 12, 18, and [Operationalizing the Four-Layer Cognitive Architecture, vol. II](https://zenodo.org/records/22991878), pp. 7, 21.
- [NornicDB policy bootstrap](https://github.com/orneryd/NornicDB/blob/dcabe2225b0a253e80e8c3489b4e96dc40a1c7ba/docs/user-guides/ebbinghaus-roynard-bootstrap.md), [session changes](https://github.com/orneryd/NornicDB/pull/2215), [typed results](https://github.com/orneryd/NornicDB/pull/2220) and [memory comparison](https://github.com/orneryd/NornicDB/pull/2221).

## Experiments and assessment

- [Shared activities and nearby messages](notes/ai-generated/shared-activity/methods.md), 22 December 2026. Junli Liang et al., [SentGraph, arXiv 2601.03014v1, p. 1](https://arxiv.org/pdf/2601.03014v1#page=1). Martin Pavlíček, Martin Kotyrba and Eva Volná, [When Does Structure Earn Its Cost?, arXiv 2612.21944v1, p. 1](https://arxiv.org/pdf/2612.21944v1#page=1). Both are preprints.

- [Checking one event before stopping](notes/ai-generated/event-completion/methods.md), 22 December 2026. Song et al., [Event Nugget and Event Coreference Annotation, pp. 39–40](https://aclanthology.org/W16-1005.pdf#page=3), 2016 workshop proceedings. Ning, Wu and Roth, [A Multi-Axis Annotation Scheme for Event Temporal Relations, pp. 1–3](https://arxiv.org/pdf/1804.07828v1#page=3), arXiv preprint v1.

- [Following a report to its responses](notes/ai-generated/reply-paths/README.md), 21 December 2026. Devarsh Gandhi et al., [Scalaris: A Scalable Enterprise Memory Architecture for Conversational AI Assistants, v1, p. 2](https://arxiv.org/pdf/2611.02612v1#page=2). Di Wu et al., [LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory, v1, p. 21](https://arxiv.org/pdf/2410.10813v1#page=21). Sewon Min et al., [Joint Passage Ranking for Diverse Multi-Answer Retrieval, v2, pp. 1–2](https://arxiv.org/pdf/2104.08445v2#page=1).
- [Speaker preference and source delivery](notes/ai-generated/speaker-paths/README.md), 21 December 2026. Haobo Zheng et al., [SpeakerMem-R1: Speaker-Centered Dual-Track Memory for Multi-Party Dialogue, v1, p. 1](https://arxiv.org/pdf/2609.26780v1#page=1). Achira Lin et al., [PERSIST: Who-What-When Memory Across Sessions for Full-Duplex Spoken Dialogue, v1, p. 1](https://arxiv.org/pdf/2610.07725v1#page=1). Ali Rahbar, [My Mom Is Not Your Mom: Measuring False Merges of Context-Dependent Reference in Agent Memory, v1, Table 1](https://arxiv.org/pdf/2612.25673v1#page=3).
- [Event routes and message cost](notes/ai-generated/event-routes/README.md), 21 December 2026. Yichen Liu et al., [Event-Centric Memory with Query-Aware Graph Augmentation for Long-Term Conversational Agents, v1, p. 1](https://arxiv.org/pdf/2610.11920v1#page=1). Yuyang Hu et al., [Memory Matters More, v1, p. 1](https://arxiv.org/pdf/2601.04726v1#page=1). Junli Liang et al., [SentGraph, v1, p. 2](https://arxiv.org/pdf/2601.03014v1#page=2).
- [Disputed sources and second guided traversal](notes/ai-generated/event-review/README.md), 21 December 2026. Hejia Zhang et al., [Multi-Agent Memory Inconsistency, v3, p. 1](https://arxiv.org/pdf/2611.22245v3#page=1). Han Wang, Archiki Prasad, Elias Stengel-Eskin and Mohit Bansal, [Retrieval-Augmented Generation with Conflicting Evidence, v2, p. 1](https://arxiv.org/pdf/2504.13079v2#page=1), COLM 2025.
- [Compact events and source visibility](notes/ai-generated/event-delivery/README.md), 21 December 2026. Nadezhda Chirkova, Thibault Formal, Vassilina Nikoulina and Stéphane Clinchant, [Provence, v1, p. 4](https://arxiv.org/pdf/2501.16214v1#page=4). Tong Chen et al., [Dense X Retrieval, v3, abstract](https://arxiv.org/abs/2312.06648v3). Fangyuan Xu, Weijia Shi and Eunsol Choi, [RECOMP, v1, abstract](https://arxiv.org/abs/2310.04408v1).

- [Reply terms and multi-page retrieval](notes/ai-generated/reply-delta/README.md), 21 December 2026. Le Zhao, Min Zhang and Shaoping Ma, [The Nature of Novelty Detection, v1, abstract](https://arxiv.org/abs/cs/0510054v1). Zhiwen Tang and Grace Hui Yang, [A Re-classification of Information Seeking Tasks and Their Computational Solutions, v3, p. 10](https://arxiv.org/pdf/1909.12425v3#page=10).

- [Request and reply links](notes/ai-generated/request-links/README.md), 21 December 2026. Xin Zheng, Tianyu Liu, Haoran Meng, Xu Wang, Yufan Jiang, Mengliang Rao, Binghuai Lin, Zhifang Sui and Yunbo Cao, [DialogQAE: N-to-N Question Answer Pair Extraction from Customer Service Chatlog, v1, p. 2, figure 1](https://arxiv.org/pdf/2212.07112v1#page=2). Rodrigo Nogueira, Wei Yang, Jimmy Lin and Kyunghyun Cho, [Document Expansion by Query Prediction, v1, p. 1, figure 1](https://arxiv.org/pdf/1904.08375v1#page=1). Ananto Nayan Bala, [What Survives Into Context: A Diagnostic for Budget-Constrained Multi-Hop RAG and When Submodular Evidence Packing Improves It, v1, p. 1](https://arxiv.org/pdf/2607.00725v1#page=1).

- [Grouping and reply selection](notes/ai-generated/topic-pages/README.md), 21 December 2026. Darren Edge, Ha Trinh, Newman Cheng, Joshua Bradley, Alex Chao, Apurva Mody, Steven Truitt, Dasha Metropolitansky, Robert Osazuwa Ness and Jonathan Larson, [From Local to Global: A GraphRAG Approach to Query-Focused Summarization, v2, p. 2](https://arxiv.org/pdf/2404.16130v2#page=2).

- [Evidence stopping study](notes/ai-generated/evidence-stop/README.md), 21 December 2026. Daeyoung Roh and Donghee Han, [HALT: Verification-Aware Stopping for Retrieval-Augmented Search Agents, v1, pp. 2, 4](https://arxiv.org/pdf/2608.02009v1#page=4).

- [Reply passage study](notes/ai-generated/reply-spans/README.md), 21 December 2026. Shih-Ting Lin and Greg Durrett, [Tradeoffs in Sentence Selection Techniques for Open-Domain Question Answering, v1, p. 1](https://arxiv.org/pdf/2009.09120v1#page=1). Junli Liang, Pengfei Zhou, Wangqiu Zhou, Wenjie Qing, Qi Zhao, Ziwen Wang, Qi Song and Xiangyang Li, [SentGraph: Hierarchical Sentence Graph for Multi-hop Retrieval-Augmented Question Answering, v1, p. 2](https://arxiv.org/pdf/2601.03014v1#page=2). Chen et al., [Dense X Retrieval v3, p. 2](https://arxiv.org/pdf/2312.06648v3#page=2).

- [Selective reply study](notes/ai-generated/reply-read/README.md), 21 December 2026. Vikas Yadav, Steven Bethard and Mihai Surdeanu, [Unsupervised Alignment-based Iterative Evidence Retrieval for Multi-hop Question Answering, v1, p. 5, equation 5](https://arxiv.org/pdf/2005.01218v1#page=5). Sahil Sen, Elias Lumer, Anmol Gulati and Vamse Kumar Subbiah, [Chronos: Temporal-Aware Conversational Agents with Structured Event Retrieval for Long-Term Memory, v1, p. 6](https://arxiv.org/pdf/2603.16862v1#page=6).

- [Selective source reads](notes/ai-generated/source-cursor/README.md), 21 December 2026. Fangyuan Xu, Weijia Shi and Eunsol Choi, [RECOMP: Improving Retrieval-Augmented LMs with Compression and Selective Augmentation, v1, §3.1, p. 3](https://arxiv.org/pdf/2310.04408v1#page=3).

- [Second read study](notes/ai-generated/field-follow/README.md), 21 December 2026. Sean MacAvaney, Nicola Tonellotto and Craig Macdonald, [Adaptive Re-Ranking with a Corpus Graph, v1, pp. 3–4](https://arxiv.org/pdf/2208.08942v1#page=4).

- [Value attachment study](notes/ai-generated/value-owner/README.md), 21 December 2026. Wenxuan Zhou, Kevin Huang, Tengyu Ma and Jing Huang, [Document-Level Relation Extraction with Adaptive Thresholding and Localized Context Pooling, v3, p. 4](https://arxiv.org/pdf/2010.11304v3#page=4).

- [Requested detail study](notes/ai-generated/requested-slot/README.md), 21 December 2026. Tavakoli et al., [BEAM v2, p. 60](https://arxiv.org/pdf/2510.27246v2#page=60). Joren et al., [Sufficient Context: A New Lens on Retrieval Augmented Generation Systems v3, §3.1](https://arxiv.org/pdf/2411.06037v3#page=4).

- Guillaume Brouillette, Faustin Kagabo, Usef Faghihi and Nadia Ghazzali, [Finding the Right Balance: Relevance and Diversity in LLM Retrieval](https://arxiv.org/abs/2610.09412v1), §4.2, p. 8. [Distinct evidence study](notes/ai-generated/distinct-evidence/README.md).

- Bhuwan Dhingra, Manzil Zaheer, Vidhisha Balachandran, Graham Neubig, Ruslan Salakhutdinov and William W. Cohen, [Differentiable Reasoning over a Virtual Knowledge Base](https://arxiv.org/abs/2002.10640v1), p. 2. [Shared mention study](notes/ai-generated/entity-hops/README.md).

- Harsh Trivedi, Niranjan Balasubramanian, Tushar Khot and Ashish Sabharwal, [Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions](https://arxiv.org/abs/2212.10509v2), p. 2. [Follow-up query study](notes/ai-generated/next-read/README.md).

- [Name registers, place roles and discussion coverage](notes/ai-generated/name-register/README.md#sources-and-replay), 21 December 2026. HippoRAG, End-to-End Neural Entity Linking, Joint Passage Ranking for Diverse Multi-Answer Retrieval and the English spaCy model.

- [Word pairs and source coverage](notes/ai-generated/word-bridges/README.md#sources-and-replay) and [registered names and access selectors](notes/ai-generated/word-bridges/access.md#evidence-and-limits), 21 December 2026. Boytsov and Kolter on lexical translation, Liu et al. on expansion, Kolitsas et al. on span candidates and the Qwen2.5-Coder base model.

- [Mention order and reported event order](notes/ai-generated/mention-units/README.md#sources-and-replay), 21 December 2026. [BEAM v2, pp. 61–62](https://arxiv.org/pdf/2510.27246v2#page=62). Ning, Wu and Roth, [A Multi-Axis Annotation Scheme v1, p. 1](https://arxiv.org/pdf/1804.07828v1#page=1). Zhang, Huang and Ning, [Syntactic-Guided Temporal Graph Transformer v1, p. 1](https://arxiv.org/pdf/2104.09570v1#page=1).
- [Action paths and field visibility](notes/ai-generated/clause-paths/README.md#sources-and-replay), 21 December 2026. Chen et al., [Dense X Retrieval v3, pp. 4–5](https://arxiv.org/pdf/2312.06648v3#page=4). Bala, [What Survives Into Context v1, pp. 4–6](https://arxiv.org/pdf/2607.00725v1#page=4).
- [Parent paths and joint alternatives](notes/ai-generated/parent-paths/README.md#sources-and-replay), 21 December 2026. Sarthi et al., [RAPTOR v1, p. 3](https://arxiv.org/pdf/2401.18059v1#page=3). Günther et al., [Late Chunking v1, p. 1](https://arxiv.org/pdf/2409.04701v1#page=1). Chen et al., [Dense X Retrieval v3, pp. 4–5](https://arxiv.org/pdf/2312.06648v3#page=4).
- [Binding observations to questions](notes/ai-generated/bound-reader/README.md#sources-and-replay), 21 December 2026. FitzGerald et al., [Large-Scale QA-SRL Parsing, v1, pp. 1–2](https://arxiv.org/pdf/1805.05377v1#page=2).

- [Expandable evidence chains](notes/ai-generated/chain-reader/README.md#sources-and-replay), 21 December 2026. Gutiérrez et al., [HippoRAG, v1, p. 2](https://arxiv.org/pdf/2405.14831v1#page=2), Chakraborty et al., [Principled Context Engineering for RAG, v1, p. 4](https://arxiv.org/pdf/2511.17908v1#page=4) and Zhou et al., [DynaKRAG, v4, p. 2](https://arxiv.org/pdf/2607.06507v4#page=2).

- [Field observations and follow-up retrieval](notes/ai-generated/field-observations/README.md#sources-and-replay), 21 December 2026. Almasian et al., [CQE, v1, p. 3](https://arxiv.org/pdf/2305.08853v1#page=3), Harper et al., [MeasEval, task 8, §4.1](https://aclanthology.org/2021.semeval-1.38.pdf#page=4) and Wu and Lin, [Retrieval-Augmented Memory Is Not Enough, v1, p. 8](https://arxiv.org/pdf/2612.28115v1#page=8).

- [Action rows and dispute visibility](notes/ai-generated/action-rows/README.md#methods-and-replay), 21 December 2026. Chen et al., [Dense X Retrieval v3](https://arxiv.org/pdf/2312.06648v3#page=2), p. 2.

- [Query reduction and evidence retention](notes/ai-generated/topic-query/README.md#evidence-and-replay), 21 December 2026. Kim et al., [ConQueR v1](https://arxiv.org/pdf/2305.12662v1#page=1), p. 1.

- [Turn and date indexes](notes/ai-generated/mention-calendar/README.md#sources-and-replay), 21 December 2026. Sen et al., [Chronos v1](https://arxiv.org/pdf/2603.16862v1#page=5), p. 5. Zou et al., [ES-Mem v2](https://arxiv.org/pdf/2601.07582v2#page=4), pp. 4–5.

- [Question clauses and temporal evidence](notes/ai-generated/question-clauses/README.md#research-used), 21 December 2026. Study bibliography, primary passages and experimental limits for Saurí and Pustejovsky, CREPE, Wang et al. and Chronos.

- [Evidence rows and ambiguity](notes/ai-generated/evidence-rows/README.md#implementation-and-replay), 21 December 2026. Hug-Mun [frozen research inputs and scripts](https://github.com/orneryd/hug-mun/tree/caf04c8c454095e617c4af5f99fc0fae519a76bc/scripts/claim-anchors), [NornicDB integration](https://github.com/orneryd/NornicDB/tree/b883a448b5d36704bb82cf041e24e381317e94ce/pkg/search), [BEAM-10M](https://huggingface.co/datasets/Mohammadta/BEAM-10M/tree/9b2096193fe74e2837e4713e483351e19817773c/data) and [fictional fixture](notes/ai-generated/temporal-agreement/routes-plan.md).

- Mohammad Tavakoli et al., [Beyond a Million Tokens](https://arxiv.org/abs/2510.27246). [BEAM dataset revision](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data). The 500K Parquet file used for transfer had SHA-256 `af05921c979355038e1761b7cde3d2dd713200dd3071b278de0200f6c7f30122`.
- [MiniLM embeddings](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) and [MS MARCO reranker](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a).
- Xiaoyang Li et al., [A Benchmark and Diagnostic Study of Epistemic Admission in Shared Agent Memory](https://arxiv.org/abs/2609.30813), especially [Appendix S](https://arxiv.org/pdf/2609.30813#page=34).
- Quentin Spencer, [Ground Truth First](https://arxiv.org/abs/2607.21962), pp. 4, 21. Danny Kim and Fernando Koch, [How Much Conversation History Does an AI Agent Need?](https://arxiv.org/abs/2611.09662).
- Mike Norton, [The Judgment Layer](https://zenodo.org/records/22025637), p. 8.

## Dependence, time and revision

- Dong et al., [Truth Discovery and Copying Detection in a Dynamic World](https://www.vldb.org/pvldb/vol2/vldb09-335.pdf) (2009) and [Global Detection of Complex Copying Relationships Between Sources](https://vldb.org/pvldb/vol3/R120.pdf) (2010).
- Ziming Wang, [TOKI](https://arxiv.org/abs/2606.06240), pp. 41–42. Vedant Patel, [Supersede](https://arxiv.org/abs/2606.27472).
- Yufeng Li et al., [Memory Echo in Single-Agent Long-Term Memory](https://arxiv.org/abs/2610.17763). Oleeviya Babu Poikarayil et al., [When Retrieval Is Not Enough](https://arxiv.org/abs/2610.36308).
- Chirag Ahuja et al., [DISCERN](https://arxiv.org/abs/2611.15729). Md Aidul Islam et al., [LEDGER](https://arxiv.org/abs/2611.20927).
- Fengrong Wan et al., [SodaMem](https://arxiv.org/abs/2608.08055). Yu Wang et al., [PolyMemDB](https://arxiv.org/abs/2608.25577). Zhenke Duan et al., [Plasmod](https://arxiv.org/abs/2612.07772).

## Model comparison

[State history study bibliography and software versions](notes/ai-generated/model-matrix/methods.md) · 17 December 2026.

[Offline five-model replay and interactive results](notes/ai-generated/model-matrix/replay.md)

[BEAM source selection, published results and annotation audit](notes/ai-generated/update-choice/README.md) · [Scoring code and public run references](notes/ai-generated/update-choice/published.md)

[Full BEAM run and scoring](notes/ai-generated/beam-full/README.md) · [Data, evaluator and reproduction](notes/ai-generated/beam-full/methods.md) · 17 December 2026.

[Full BEAM comparisons with BGE-M3](notes/ai-generated/beam-m3/README.md) · [Models, data and scoring](notes/ai-generated/beam-m3/methods.md) · 17 December 2026.

[Temporal ledger, source loss and local Qwen/Gemma mock](notes/ai-generated/ledger-first/README.md) · [Release replay and query term tests](notes/ai-generated/ledger-query/README.md) · [Reproduction](notes/ai-generated/ledger-query/reproduce.md) · 17 December 2026.

[Supporting clauses and fresh hybrid comparison](notes/ai-generated/ledger-clauses/README.md) · [Methods and source links](notes/ai-generated/ledger-clauses/methods.md) · [Interactive comparison](notes/ai-generated/ledger-clauses/index.html) · 17 December 2026.

[Temporal chains in conversation ingestion](notes/ai-generated/ledger-chain/README.md) · [Methods and source links](notes/ai-generated/ledger-chain/methods.md) · [Interactive history and comparison](notes/ai-generated/ledger-chain/index.html) · 17 December 2026.

[Identity admission and Lean proofs](notes/ai-generated/ledger-identity/README.md) · [Method and sources](notes/ai-generated/ledger-identity/methods.md) · [Synthetic examples](notes/ai-generated/ledger-identity/index.html) · 17 December 2026.

[Minimum identity evidence](notes/ai-generated/identity-minimum/README.md) · [Proofs and reproduction](notes/ai-generated/identity-minimum/methods.md) · [Interactive bike inventory](notes/ai-generated/identity-minimum/index.html) · 17 December 2026.

[Provisional identity through time](notes/ai-generated/provisional/README.md) · [Methods and sources](notes/ai-generated/provisional/methods.md) · [Protocol](notes/ai-generated/provisional/protocol.md)

[Event classification beyond possession](notes/ai-generated/event-frames/README.md) · [Methods and sources](notes/ai-generated/event-frames/methods.md) · [Protocol](notes/ai-generated/event-frames/protocol.md) · 17 December 2026.

[Intent, occurrence, outcome and effects](notes/ai-generated/occurrence/README.md) · [Methods and sources](notes/ai-generated/occurrence/methods.md) · [Interactive example](notes/ai-generated/occurrence/index.html) · 17 December 2026.

[Two timelines and the prior action](notes/ai-generated/dual/README.md) · [Methods and release replay](notes/ai-generated/dual/methods.md) · [Lean checks](notes/ai-generated/dual/axioms.txt) · 17 December 2026.

[Earlier reports in single-pair ingestion](notes/ai-generated/chain-context/README.md) · [Methods and sources](notes/ai-generated/chain-context/methods.md) · [Lean checks](notes/ai-generated/chain-context/axioms.txt) · 17 December 2026.

[Co-reporting, order, outcomes and causes](notes/ai-generated/relations/README.md) · [Methods and sources](notes/ai-generated/relations/methods.md) · [Proof inventory](notes/ai-generated/relations/axioms.txt) · 17 December 2026.

[Event days and report turns](notes/ai-generated/two-clocks/README.md) · [Methods and sources](notes/ai-generated/two-clocks/methods.md) · [Proof inventory](notes/ai-generated/two-clocks/axioms.txt) · 17 December 2026.

[Classifying date roles with Qwen](notes/ai-generated/date-roles/README.md) · [Methods and sources](notes/ai-generated/date-roles/methods.md) · [Proof inventory](notes/ai-generated/date-roles/axioms.txt) · 17 December 2026.

[Entity-first hybrid retrieval](notes/ai-generated/entity-first/README.md) · [Methods and sources](notes/ai-generated/entity-first/methods.md) · [Proof inventory](notes/ai-generated/entity-first/axioms.txt) · 17 December 2026.

[History and question contracts](notes/ai-generated/resolve/README.md) · [Methods, proofs and sources](notes/ai-generated/resolve/methods.md) · 17 December 2026.

[Associations and verified facts](notes/ai-generated/promotion/README.md) · [Methods and sources](notes/ai-generated/promotion/methods.md) · [Proof inventory](notes/ai-generated/promotion/axioms.txt) · 17 December 2026.

[Semantic claims and entity resolution](notes/ai-generated/semantics/README.md) · [Methods and sources](notes/ai-generated/semantics/methods.md) · [Access tiers](notes/ai-generated/semantics/access.md) · 17 December 2026.

[Temporal semantic indexing](notes/ai-generated/semantics/temporal.md) · [Dated replay](notes/ai-generated/semantics/time-packets.csv) · 17 December 2026.

[Implicit event dates and observation retrieval](notes/ai-generated/implicit-time/README.md) · [Methods and sources](notes/ai-generated/implicit-time/methods.md) · 17 December 2026.

[Parallel search and verification](notes/ai-generated/intersection/README.md) · [Methods and sources](notes/ai-generated/intersection/methods.md) · [Proof inventory](notes/ai-generated/intersection/axioms.txt) · 17 December 2026.

[Shared event ingestion](notes/ai-generated/shared-events/README.md) · [Methods and sources](notes/ai-generated/shared-events/methods.md) · [Proof inventory](notes/ai-generated/shared-events/axioms.txt) · 17 December 2026.

[Participant and property selection](notes/ai-generated/event-properties/README.md) · [Methods](notes/ai-generated/event-properties/methods.md) · [Past Corp harness audit and primary sources](notes/ai-generated/event-properties/prior.md) · 17 December 2026.

[Measurement binding and live temporal retrieval](notes/ai-generated/measure-bindings/README.md) · [Methods and sources](notes/ai-generated/measure-bindings/methods.md) · [Proof inventory](notes/ai-generated/measure-bindings/axioms.txt) · 17 December 2026.

[BEAM calendar coverage and local corrections v1](notes/ai-generated/temporal-coverage/README.md) · [Census](notes/ai-generated/temporal-coverage/coverage.csv) · 17 December 2026.

[Temporal ingestion, date roles and evidence coverage](notes/ai-generated/temporal-ingest/README.md) · [Sources, checks and reproduction](notes/ai-generated/temporal-ingest/methods.md) · 17 December 2026.

[Luna, Qwen and deterministic temporal ingestion](notes/ai-generated/temporal-ingest-luna/README.md) · [Methods, pricing and sources](notes/ai-generated/temporal-ingest-luna/methods.md) · 18 December 2026.

[Milestone links and inferred dates](notes/ai-generated/temporal-milestones/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-milestones/methods.md) · 18 December 2026.

[Cypher endpoint and handoff experiment](notes/ai-generated/temporal-endpoints/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-endpoints/methods.md) · 18 December 2026.

[Independent ingestion decisions](notes/ai-generated/temporal-axes/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-axes/methods.md) · 18 December 2026.

[Source spans and entity timelines](notes/ai-generated/temporal-spans/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-spans/methods.md) · 18 December 2026.

[Observation dates and activity ends](notes/ai-generated/temporal-observations/README.md) · [Methods, proof limits and sources](notes/ai-generated/temporal-observations/methods.md) · 18 December 2026.

[Activity duration, schedule deviation and elapsed time](notes/ai-generated/temporal-quantities/README.md) · [Methods, sources and verification](notes/ai-generated/temporal-quantities/methods.md) · 18 December 2026.

[Resolving event pairs before looking up quantities](notes/ai-generated/temporal-resolution/README.md) · [Methods, sources and proof limits](notes/ai-generated/temporal-resolution/methods.md) · 18 December 2026.

[Splitting reports and jointly selecting events](notes/ai-generated/temporal-joint/README.md) · [Methods, sources and proof limits](notes/ai-generated/temporal-joint/methods.md) · 18 December 2026.

[Luna, searchable leads and calendar arithmetic](notes/ai-generated/temporal-leads/README.md) · [Methods, sources and proof limits](notes/ai-generated/temporal-leads/methods.md) · 18 December 2026.

[Linking events to neighboring dates](notes/ai-generated/temporal-neighbor/README.md) · [Methods, proof limits and sources](notes/ai-generated/temporal-neighbor/methods.md) · 18 December 2026.

[Preserving competing events across retrieval channels](notes/ai-generated/temporal-competing/README.md) · [Methods, sources and verification](notes/ai-generated/temporal-competing/methods.md) · 18 December 2026.

[Independent event fields during ingestion](notes/ai-generated/temporal-fields/README.md) · [Methods, sources and verification](notes/ai-generated/temporal-fields/methods.md) · 18 December 2026.

[Incomplete event identities and temporal corroboration](notes/ai-generated/temporal-partial/README.md) · [Methods, sources and verification](notes/ai-generated/temporal-partial/methods.md) · 18 December 2026.

[Separating reports from requests and preserving search alternatives](notes/ai-generated/temporal-requests/README.md) · [Methods and proofs](notes/ai-generated/temporal-requests/methods.md) · [Duration review](notes/ai-generated/temporal-requests/review.md) · 18 December 2026.

[Corroboration of implied events](notes/ai-generated/temporal-presupposition/README.md) · [Methods, failure analysis and proofs](notes/ai-generated/temporal-presupposition/methods.md) · 18 December 2026.

[Semantic proposals and deterministic verification](notes/ai-generated/temporal-semantic/README.md) · [Methods, prompt diagnostics and Lean proofs](notes/ai-generated/temporal-semantic/methods.md) · 18 December 2026.

[Missing attributes and conflicting event details](notes/ai-generated/temporal-attributes/README.md) · [Methods, proofs and evidence reach](notes/ai-generated/temporal-attributes/methods.md) · 18 December 2026.

[Independent endpoint retrieval and temporal chains](notes/ai-generated/temporal-independent/README.md) · [Methods, evidence and proofs](notes/ai-generated/temporal-independent/methods.md) · 18 December 2026.

[Assertion-level temporal chains](notes/ai-generated/temporal-assertions/README.md) · [Methods, proofs and replay](notes/ai-generated/temporal-assertions/methods.md) · 18 December 2026.

[Surrounding identity and correction events](notes/ai-generated/temporal-referents/README.md) · [Methods, proofs and history query](notes/ai-generated/temporal-referents/methods.md) · 18 December 2026.

[Historical correction targeting](notes/ai-generated/temporal-history/README.md) · [Methods and replay](notes/ai-generated/temporal-history/methods.md) · [ANCS, dependency checks and sources](notes/ai-generated/temporal-history/ancs.md) · 18 December 2026.

[Independent support after corrections](notes/ai-generated/temporal-support/README.md) · [Sources, methods and replay](notes/ai-generated/temporal-support/methods.md) · 18 December 2026.

[Observation, quotation and correction](notes/ai-generated/temporal-provenance/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-provenance/methods.md) · 18 December 2026.

[Compound actions and participants](notes/ai-generated/temporal-compounds/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-compounds/methods.md) · 18 December 2026.

[Schedule changes and participant references](notes/ai-generated/temporal-lifecycle/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-lifecycle/methods.md) · 18 December 2026.

[Scoped subject retrieval](notes/ai-generated/temporal-subjects/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-subjects/methods.md) · 18 December 2026.

[Shared event fields and date precision](notes/ai-generated/temporal-frames/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-frames/methods.md) · 18 December 2026.

[Partial events, field verification and date retention](notes/ai-generated/temporal-partials/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-partials/methods.md) · 18 December 2026.

[Date attachment and joint selection](notes/ai-generated/temporal-attachments/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-attachments/methods.md) · 18 December 2026.

[Optional event hints with intact passages](notes/ai-generated/temporal-hints/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-hints/methods.md) · 18 December 2026.

[Temporal agreement, aliases and Seattle dispatch](notes/ai-generated/temporal-agreement/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-agreement/methods.md) · 18 December 2026.

[Separating event roles from deadlines](notes/ai-generated/temporal-roles/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-roles/methods.md) · 18 December 2026.

[Joint activities, dates and fictional reports](notes/ai-generated/temporal-joint-roles/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-joint-roles/methods.md) · 18 December 2026.

[Separate identity, activity and time passes](notes/ai-generated/temporal-specialists/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-specialists/methods.md) · 18 December 2026.

[Provisional retrieval and verified answers](notes/ai-generated/temporal-answer-gate/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-answer-gate/methods.md) · 18 December 2026.

[Separating assertions before date extraction](notes/ai-generated/temporal-speech/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-speech/methods.md) · 19 December 2026.

[Question intent before temporal queries](notes/ai-generated/temporal-query-intent/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-query-intent/methods.md) · 19 December 2026.

[Separating event identity from evidence](notes/ai-generated/temporal-event-evidence/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-event-evidence/methods.md) · 19 December 2026.

[Participant roles and conflicting schedules](notes/ai-generated/temporal-participants/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-participants/methods.md) · 19 December 2026.

[Independent schedule revisions](notes/ai-generated/temporal-revisions/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-revisions/methods.md) · 19 December 2026.

[Implicit schedules in noun phrases](notes/ai-generated/temporal-nominals/README.md) · [Methods, sources and replay](notes/ai-generated/temporal-nominals/methods.md) · 19 December 2026.

[Which action owns the date?](notes/ai-generated/temporal-action-dates/README.md) · 19 December 2026.

[Linked actions and Luna question readings](notes/ai-generated/temporal-actions/README.md) · [Methods and sources](notes/ai-generated/temporal-actions/methods.md) · 19 December 2026.

[Parallel initial retrieval](notes/ai-generated/temporal-parallel/README.md) · [Methods and sources](notes/ai-generated/temporal-parallel/methods.md) · 19 December 2026.

[Reconstructing individual assertions](notes/ai-generated/temporal-reconstruction/README.md) · [Methods and sources](notes/ai-generated/temporal-reconstruction/methods.md) · 19 December 2026.

[Participant, action, object and temporal matching](notes/ai-generated/temporal-bindings/README.md) · [Methods and sources](notes/ai-generated/temporal-bindings/methods.md) · 19 December 2026.

[Event stages and sighting clocks](notes/ai-generated/temporal-stages/README.md) · [Methods and sources](notes/ai-generated/temporal-stages/methods.md) · 19 December 2026.

[Typed temporal facts and deadline revisions](notes/ai-generated/temporal-fact-times/README.md) · [Methods and sources](notes/ai-generated/temporal-fact-times/methods.md) · 19 December 2026.

[Year evidence and conditional schedules](notes/ai-generated/temporal-qualified/README.md) · [Methods and sources](notes/ai-generated/temporal-qualified/methods.md) · 19 December 2026.

[Event identity and second retrieval](notes/ai-generated/temporal-requery/README.md) · [Methods and sources](notes/ai-generated/temporal-requery/methods.md) · 19 December 2026.

[Reopening provisional event choices](notes/ai-generated/temporal-reconsider/README.md) · [Methods and sources](notes/ai-generated/temporal-reconsider/methods.md) · 19 December 2026.

[Contradictions and event identity](notes/ai-generated/temporal-contradiction/README.md) · [Methods and sources](notes/ai-generated/temporal-contradiction/methods.md) · 19 December 2026.

[Comparable Luna identities for questions and assertions](notes/ai-generated/temporal-comparable/README.md) · [Methods and sources](notes/ai-generated/temporal-comparable/methods.md) · 19 December 2026.

[Event claims and evidence spans](notes/ai-generated/temporal-claim-links/README.md) · [Methods and sources](notes/ai-generated/temporal-claim-links/methods.md) · 19 December 2026.

[Uncertainty attached to assertions and time relationships](notes/ai-generated/temporal-qualifier-scope/README.md) · [Methods and sources](notes/ai-generated/temporal-qualifier-scope/methods.md) · 19 December 2026.

[Event certainty and precision of time and location](notes/ai-generated/temporal-precision/README.md) · [Methods and sources](notes/ai-generated/temporal-precision/methods.md) · 19 December 2026.

[Independent observations and candidate intersections](notes/ai-generated/temporal-origin-intersection/README.md) · [Methods and sources](notes/ai-generated/temporal-origin-intersection/methods.md) · 19 December 2026.

[Same-speaker clarification and delayed details](notes/ai-generated/temporal-clarification/README.md) · [Methods and sources](notes/ai-generated/temporal-clarification/methods.md) · 19 December 2026.

[Event identity, temporal evidence and database precedents](notes/ai-generated/literature-20261219/README.md) · [Citation checks and search](notes/ai-generated/literature-20261219/library.md) · [Versioned PDF catalog](notes/ai-generated/literature-20261219/catalog.csv) · 19 December 2026.

[Speaker identity, corrections and replay](notes/ai-generated/arxiv-20261219/README.md) · [Six arXiv versions](notes/ai-generated/arxiv-20261219/catalog.csv) · 19 December 2026.

[Speaker-relative ownership and event stage](notes/ai-generated/temporal-stage-owner/README.md) · [Methods and sources](notes/ai-generated/temporal-stage-owner/methods.md) · 19 December 2026.

[Activities, actions and source field attention](notes/ai-generated/temporal-activity-action/README.md) · [Methods and sources](notes/ai-generated/temporal-activity-action/methods.md) · 19 December 2026.

[AttentionIndex, native fusion and speaker checks](notes/ai-generated/temporal-attention-dials/README.md) · [Methods and sources](notes/ai-generated/temporal-attention-dials/methods.md) · 19 December 2026.

[Temporal lookalikes and the top-five evidence limit](notes/ai-generated/temporal-attention-contrasts/README.md) · 19 December 2026.

[AttentionIndex replication on the updated release branch](notes/ai-generated/temporal-attention-contrasts/replay.md) · 19 December 2026.

[Context budgets and joint event selection](notes/ai-generated/temporal-attention-window/README.md) · [Methods and sources](notes/ai-generated/temporal-attention-window/methods.md) · 19 December 2026.

[Timelines with linked source excerpts](notes/ai-generated/temporal-source-links/README.md) · [Methods and sources](notes/ai-generated/temporal-source-links/methods.md) · 19 December 2026.

[Checking source words before calculating elapsed days](notes/ai-generated/temporal-source-witness/README.md) · [Methods and sources](notes/ai-generated/temporal-source-witness/methods.md) · 19 December 2026.

[One assertion per event](notes/ai-generated/temporal-assertion-choice/README.md) · [Methods and sources](notes/ai-generated/temporal-assertion-choice/methods.md) · 19 December 2026.

[Separate identity and date retrieval](notes/ai-generated/temporal-dual-evidence/README.md) · [Methods and sources](notes/ai-generated/temporal-dual-evidence/methods.md) · 19 December 2026.

[Source-linked statements in report order](notes/ai-generated/temporal-event-spans/README.md) · [Methods, proof bounds and inputs](notes/ai-generated/temporal-event-spans/methods.md) · 19 December 2026.

[Searching again from report evidence](notes/ai-generated/temporal-event-requery/README.md) · [Methods, proof limits and inputs](notes/ai-generated/temporal-event-requery/methods.md) · 19 December 2026.

[Missing years and conditional clocks](notes/ai-generated/temporal-event-year/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-event-year/methods.md) · 19 December 2026.

[Scope of temporal evidence](notes/ai-generated/temporal-event-scope/README.md) · [Methods, prior inputs and proof limits](notes/ai-generated/temporal-event-scope/methods.md) · 19 December 2026.

[Event identity and assertion agreement](notes/ai-generated/temporal-identity-check/README.md) · [Methods, proof limits and sources](notes/ai-generated/temporal-identity-check/methods.md) · 19 December 2026.

[One date link per action](notes/ai-generated/temporal-date-links/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-date-links/methods.md) · 19 December 2026.

[Elapsed time with missing years](notes/ai-generated/temporal-elapsed/README.md) · [Methods, sources and proof limits](notes/ai-generated/temporal-elapsed/methods.md) · 20 December 2026.

[Activity instances and competing dates](notes/ai-generated/temporal-activity-instance/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-activity-instance/methods.md) · 20 December 2026.

[Operation routing and interval order](notes/ai-generated/temporal-operation-router/README.md) · [Methods, proofs and sources](notes/ai-generated/temporal-operation-router/methods.md) · 20 December 2026.

[Reopening source assertions for timeline questions](notes/ai-generated/temporal-reopen-source/README.md) · [Reader, sources and proof limits](notes/ai-generated/temporal-reopen-source/methods.md) · 20 December 2026.

[Overlapping report windows and alternative trips](notes/ai-generated/temporal-action-windows/README.md) · [Methods, sources and proof limits](notes/ai-generated/temporal-action-windows/methods.md) · 20 December 2026.

[Conversation order, individual assertions and fictional follow-ups](notes/ai-generated/temporal-timeline-axes/README.md) · [Methods, evaluator and proof limits](notes/ai-generated/temporal-timeline-axes/methods.md) · 20 December 2026.

[Self-contained event lines and linked witness reports](notes/ai-generated/temporal-line-evidence/README.md) · [Protocol, methods and verification](notes/ai-generated/temporal-line-evidence/methods.md) · 20 December 2026.

[Actor context study bibliography and software versions](notes/ai-generated/temporal-actor-context/methods.md) · 20 December 2026.

[Repeated event study bibliography and software versions](notes/ai-generated/temporal-repeated-events/methods.md) · 20 December 2026.

[Isolated event selection, answer layouts and fictional follow-ups](notes/ai-generated/temporal-layout-reader/README.md) · [Sources, methods and proof limits](notes/ai-generated/temporal-layout-reader/methods.md) · 20 December 2026.

[Source inventories and whole-answer audit](notes/ai-generated/temporal-source-inventory/README.md) · [Methods, inputs and verification](notes/ai-generated/temporal-source-inventory/methods.md) · 20 December 2026.

[Separate action searches and evidence allocation](notes/ai-generated/temporal-action-dials/README.md) · [Methods, sources and proof limits](notes/ai-generated/temporal-action-dials/methods.md) · 20 December 2026.

[Search from original assertions](notes/ai-generated/temporal-source-bridges/README.md) · [Methods and sources](notes/ai-generated/temporal-source-bridges/methods.md) · 20 December 2026.

[One assertion per proposed event](notes/ai-generated/temporal-single-event/README.md) · [Methods and sources](notes/ai-generated/temporal-single-event/methods.md) · 20 December 2026.

[Evidence before drafting](notes/ai-generated/temporal-prewrite/README.md) · [Methods, sources and verification](notes/ai-generated/temporal-prewrite/methods.md) · 20 December 2026.

[Late corrections and adjacent evidence](notes/ai-generated/joint-evidence/README.md) · [Methods, sources and proof limits](notes/ai-generated/joint-evidence/methods.md) · 20 December 2026.

[Which evidence would distinguish the remaining histories?](notes/ai-generated/clarify/README.md) · [Methods, sources and proof limits](notes/ai-generated/clarify/methods.md) · 20 December 2026.

[Which missing observation should we ask for?](notes/ai-generated/next-question/README.md) · [Methods and sources](notes/ai-generated/next-question/methods.md) · 20 December 2026.

[Can neighboring turns fill in missing events?](notes/ai-generated/chain-gaps/README.md) · [Methods, sources and calibration](notes/ai-generated/chain-gaps/methods.md) · 20 December 2026.

[Can two reports describe the same event?](notes/ai-generated/event-equivalence/README.md) · [Methods and sources](notes/ai-generated/event-equivalence/methods.md) · 20 December 2026.

[Can a correction rescue an impossible timeline?](notes/ai-generated/path-admission/README.md) · [Methods and sources](notes/ai-generated/path-admission/methods.md) · 20 December 2026.

[Which evidence can we safely leave out?](notes/ai-generated/preserve-paths/README.md) · [Methods and sources](notes/ai-generated/preserve-paths/methods.md) · 20 December 2026.

[Which clock should the answer use?](notes/ai-generated/which-clock/README.md) · [Methods and sources](notes/ai-generated/which-clock/methods.md) · 20 December 2026.

[Can a consistent timeline still be wrong?](notes/ai-generated/topic-history/README.md) · [Methods and sources](notes/ai-generated/topic-history/methods.md) · 20 December 2026.

[Where did BEAM lose credit?](notes/ai-generated/document-evidence/README.md) · [Methods and sources](notes/ai-generated/document-evidence/methods.md) · 20 December 2026.

[Where does the second search lose evidence?](notes/ai-generated/evidence-gaps/README.md) · [Methods and sources](notes/ai-generated/evidence-gaps/methods.md) · 20 December 2026.

[Can the reader use the extra evidence?](notes/ai-generated/timeline-space/README.md) · [Methods and sources](notes/ai-generated/timeline-space/methods.md) · 20 December 2026.

[Can we retrieve both ends of a timeline?](notes/ai-generated/literal-evidence/README.md) · [Methods and sources](notes/ai-generated/literal-evidence/methods.md) · 20 December 2026.

[Which memories should fade?](notes/ai-generated/episode-context/README.md) · [Methods and sources](notes/ai-generated/episode-context/methods.md) · 20 December 2026.

[Can a quotation be traced without a source ID?](notes/ai-generated/source-traces/README.md) · [Methods and sources](notes/ai-generated/source-traces/methods.md) · 20 December 2026.

[Where do the missing replies go?](notes/ai-generated/dialogue-links/README.md) · [Methods and sources](notes/ai-generated/dialogue-links/methods.md) · 20 December 2026.

[What happens when a topic comes back?](notes/ai-generated/topic-return/README.md) · [Methods and sources](notes/ai-generated/topic-return/methods.md) · 20 December 2026.

[Which replies answer the request?](notes/ai-generated/answer-clauses/README.md) · [Methods and sources](notes/ai-generated/answer-clauses/methods.md) · 20 December 2026.

[How much of a conversation should a summary retrieve?](notes/ai-generated/source-balance/README.md) · [Methods and sources](notes/ai-generated/source-balance/methods.md) · 20 December 2026.

[Follow-up retrieval, signed claims and fictional report histories](notes/ai-generated/claim-anchors/README.md) · [Sources and procedure](notes/ai-generated/claim-anchors/README.md#reproduce) · 21 December 2026.

[Zhu et al., Scalable MatMul-free language modeling on neuromorphic hardware, and Abreu et al., Neuromorphic Principles for Efficient Large Language Models on Intel Loihi 2](notes/ai-generated/claim-anchors/state.md#what-the-underlying-research-says) · [Implementation and transfer test](notes/ai-generated/claim-anchors/state.md#what-we-borrowed) · 21 December 2026.

[Entity histories, index scope and fictional report retrieval](notes/ai-generated/entity-memory/README.md#reproduce) · 21 December 2026.

[Open model conversion, MMfreeLM and retrieval-guided generation](notes/ai-generated/weight-bridge/README.md#primary-sources-and-transfer-limits) · 21 December 2026.

[Embedded MMfreeLM, Apple Metal and Qwen controls](notes/ai-generated/offline-rows/README.md#reproduce) · 21 December 2026.

## Local operation models

The [Heimdall assistant study bibliography](notes/ai-generated/heimdall-assistant/README.md#architecture-influences) records the classifier, subword and ternary weight references consulted on 21 December 2026.

The [operation transfer experiment](notes/ai-generated/assistant-transfer/README.md#method-and-cost) links the frozen Qwen configuration, Hugging Face release, training code and earlier classifier study, checked 21 December 2026.

The [time and scope follow-up](notes/ai-generated/assistant-scope/README.md#measurement) identifies the retained architecture, lookup controls and prior pinned software, checked 21 December 2026.

The [token guidance study bibliography](notes/ai-generated/token-guidance/README.md#literature-reviewed) lists the primary abstracts consulted on 21 December 2026 for graph decoding, policy constraints and incomplete evidence.

The [multi-statement study](notes/ai-generated/statement-generation/README.md#reproduction) records the fixed model revisions, synthetic questions, scoring code and database controls used on 21 December 2026.

The [live-generation experiment](notes/ai-generated/live-generation/README.md#reproduction) records the published model artifacts, database revision, shipped Qwen and prior controls used on 21 December 2026.

The [mixed-precision study](notes/ai-generated/mixed-precision/README.md#reproduction-and-sources) records the Gemma 3 snapshot, training recipe, Qwen control, graph data and model comparisons on 21 December 2026.

The [counterfactual pair study](notes/ai-generated/counter-pairs/README.md#reproduction) records the pinned model, router, host and database inputs for the 21 December 2026 training and verification timing tests.

The [citation pairing and fusion study](notes/ai-generated/citation-pairs/README.md#scope-and-reproduction) records the 21 December 2026 model, Metal implementation, host, read protocol and comparison inputs.

The [size comparison and decision contract](notes/ai-generated/size-study/README.md#method-and-reproduction) records the 21 December 2026 checkpoint variants, database fixture, model controls and replay commands.

The [clarification study](notes/ai-generated/claim-policy/README.md#reproduction-and-limits) records the 21 December 2026 training, graph read, frozen router files, Qwen control and independent projection inputs.

The [next evidence study](notes/ai-generated/evidence-choice/README.md#reproduce) records the 21 December 2026 catalog and model inputs, synthetic panel, source attribution control and archived results.

The [scope closure study](notes/ai-generated/scope-end/README.md#reproduction) records the 21 December 2026 ordered graph reader, frozen model inputs, Lean verification and omission controls.

[Native logical cursor](notes/ai-generated/logical-cursor/README.md), 21 December 2026. Fariz Darari, Simon Razniewski, Radityo Eko Prasojo and Werner Nutt, [Enabling Fine-grained RDF Data Completeness Assessment, arXiv 1604.08377v1, p. 5, Definition 1](https://arxiv.org/pdf/1604.08377v1#page=5). The study links the implementation, frozen controls, data terms and proof.

[Entity timelines](notes/ai-generated/entity-timelines/README.md), 21 December 2026. Martin Pavlíček, Martin Kotyrba and Eva Volná, [When Does Structure Earn Its Cost? Graph Paths, Model-Guided Flat Search and the Judge in Multi-Hop Fact-Checking, arXiv 2612.21944v1, p. 1](https://arxiv.org/pdf/2612.21944v1#page=1). This preprint informs the proposed follow-up after the replay. The study links the source fixtures, earlier evidence, software and proof.

[Reserving whole exchanges](notes/ai-generated/exchange-reserve/README.md), 21 December 2026. Ananto Nayan Bala, [What Survives Into Context, arXiv 2607.00725v1, pp. 1–2](https://arxiv.org/pdf/2607.00725v1#page=1), and Martin Pavlíček, Martin Kotyrba and Eva Volná, [When Does Structure Earn Its Cost?, arXiv 2612.21944v1, p. 1](https://arxiv.org/pdf/2612.21944v1#page=1). Both are preprints. The study links the source data, prior runs, native reader and proof.

[All visible reply starts](notes/ai-generated/reply-frontier/README.md), 21 December 2026. Jiale Han, Austin Cheung, Yubai Wei, Zheng Yu, Xusheng Wang, Bing Zhu and Yi Yang, [RAG Meets Temporal Graphs, arXiv 2510.13590v1, p. 4](https://arxiv.org/pdf/2510.13590v1#page=4), and Ananto Nayan Bala, [What Survives Into Context, arXiv 2607.00725v1, pp. 1–2](https://arxiv.org/pdf/2607.00725v1#page=1). These preprints provide context for the selection study. The note links implementations, data and controls.

[Incremental reply evidence](notes/ai-generated/reply-contribution/README.md), 21 December 2026. Guillaume Brouillette, Faustin Kagabo, Usef Faghihi and Nadia Ghazzali, [Finding the Right Balance, arXiv 2610.09412v1, pp. 1–2](https://arxiv.org/pdf/2610.09412v1#page=1), candidate redundancy. Yifan Wang, Xinkui Lin, Yongxiu Xu, Shen Gao, Ruochen Yang, Kun Huang, Yubin Wang, Jie Wu, Wei Liu, Jian Luan, Hongbo Xu and Shuo Shang, [Where to Look and What to Use, arXiv 2609.07093v2, pp. 1, 3](https://arxiv.org/pdf/2609.07093v2#page=3), locating evidence inside retrieved memory. Both are preprints. Frozen data and software follow the preceding reply study.

[Full-price assertion scoring](notes/ai-generated/reply-assertions/README.md), 21 December 2026. Yifan Wang, Xinkui Lin, Yongxiu Xu, Shen Gao, Ruochen Yang, Kun Huang, Yubin Wang, Jie Wu, Wei Liu, Jian Luan, Hongbo Xu and Shuo Shang, [Where to Look and What to Use, arXiv 2609.07093v2, pp. 1, 3](https://arxiv.org/pdf/2609.07093v2#page=3). Ananto Nayan Bala, [What Survives Into Context, arXiv 2607.00725v1, p. 5](https://arxiv.org/pdf/2607.00725v1#page=5). Preprints on segment localization and budgeted coverage. Inputs, source terms and prior controls follow the incremental reply study.

[Collection coverage and witness retention](notes/ai-generated/field-cover/README.md), 21 December 2026. Ananto Nayan Bala, [What Survives Into Context, arXiv 2607.00725v1, p. 5](https://arxiv.org/pdf/2607.00725v1#page=5), marginal coverage under a token budget. Xiaoyang Li, Yiqi Wang, Chencheng Zhu, Ke Xu, Wencheng Yang, Zequn Sun, Pingan Song, Yiqun Duan and Taotao Cai, [A Benchmark and Diagnostic Study of Epistemic Admission in Shared Agent Memory, arXiv 2609.30813v1, Appendix N, p. 29](https://arxiv.org/pdf/2609.30813v1#page=29), provenance and assertion grading. Both are preprints. Prior data and software follow the full-price assertion study.

[Event and source witnesses](notes/ai-generated/event-witness/README.md), 21 December 2026. Zhiyi Song, Ann Bies, Stephanie Strassel, Joe Ellis, Teruko Mitamura, Hoa Trang Dang, Yukari Yamakawa and Sue Holm, [Event Nugget and Event Coreference Annotation, W16-1005, p. 39](https://aclanthology.org/W16-1005.pdf#page=3), 2016 workshop paper on mention grouping. Takumi Otsuka, Kentaroh Toyoda, Alex Leung and Bhuvaneswari U, [Losing Track of Sources, arXiv 2612.28144v1, p. 8, Table 8](https://arxiv.org/pdf/2612.28144v1#page=8), preprint on source revocation. Data and software follow the collection coverage study.

[Question-to-event binding](notes/ai-generated/question-event/README.md), 21 December 2026. Haobo Zheng, Tan Tang, Yan Chen, Weijie Wang and Yingcai Wu, [SpeakerMem-R1, arXiv 2609.26780v1, p. 4, Figure 2](https://arxiv.org/pdf/2609.26780v1#page=4), preprint on attributed evidence. Data, action parser and frozen graph controls follow the event witness and action row studies.

[Predicting the evidence source](notes/ai-generated/evidence-owner/README.md), 21 December 2026. Haobo Zheng, Tan Tang, Yan Chen, Weijie Wang and Yingcai Wu, [SpeakerMem-R1, arXiv 2609.26780v1, p. 4, Eq. 3](https://arxiv.org/pdf/2609.26780v1#page=4). Yifan Wang, Xinkui Lin, Yongxiu Xu, Shen Gao, Ruochen Yang, Kun Huang, Yubin Wang, Jie Wu, Wei Liu, Jian Luan, Hongbo Xu and Shuo Shang, [Where to Look and What to Use, arXiv 2609.07093v2, p. 5, Eqs. 13–17](https://arxiv.org/pdf/2609.07093v2#page=5). Preprints on attributed evidence and passage localization. Data and graph controls follow the question-to-event study.

[Combining readers](notes/ai-generated/combine-readers/README.md), 21 December 2026. Ananto Nayan Bala, [What Survives Into Context, arXiv 2607.00725v1, pp. 1–2](https://arxiv.org/pdf/2607.00725v1#page=2), preprint on evidence under a budget. Inputs and controls follow the evidence-owner and reply-assertions studies. [Parsing bibliography and limits](notes/ai-generated/combine-readers/parsing.md) covers Gordon and Matskevich, DELPH-IN, ACE, Ma et al., Saurí and Pustejovsky, TimeML and SUTime.

[English grammar and dependency parsing](notes/ai-generated/erg-reader/README.md), 21 December 2026. Eyal Stolov, Yoav Goldberg and Oren Glickman, [Similar but Not Asserted, RELEVER, arXiv 2612.19826v1, pp. 3–4](https://arxiv.org/pdf/2612.19826v1#page=3), preprint on directed relation evidence. [Parser sources, digests, dependencies and frozen datasets](notes/ai-generated/erg-reader/methods.md#inputs-and-versions) include DELPH-IN ERG 2018, ACE 0.9.34, PyDelphin 1.11.0 and the existing spaCy action projection.

[Candidate selection follow-up](notes/ai-generated/erg-reader/README.md#what-to-test-next), 21 December 2026. Chi-Jen Wu and Jerry Chun-Wei Lin, [Retrieval-Augmented Memory Is Not Enough, arXiv 2612.28115v1, p. 13](https://arxiv.org/pdf/2612.28115v1#page=13), preprint on temporal validity and a separate retraction channel.

[Event retrieval before lexical filtering](notes/ai-generated/event-frontier/README.md), 21 December 2026. Yichen Liu, Chunfeng Yuan, Haowei Liu, Wenjuan Li, Zefeng Lin, Bing Li, Xu Chen and Weiming Hu, [Event-Centric Memory with Query-Aware Graph Augmentation for Long-Term Conversational Agents, arXiv 2610.11920v1, p. 5](https://arxiv.org/pdf/2610.11920v1#page=5), preprint on independent attribute retrieval and rank fusion. [Software, frozen source data and limitations](notes/ai-generated/event-frontier/methods.md).

Maxim Zhelnin, Dmitry Redko, Daniil Volkov, Anna Volodkevich, Petr Sokerin, Valeriy Shevchenko, Egor Shvetsov, Alexey Vasilev, Darya Denisova, Ruslan Izmailov and Alexey Zaytsev, [Faster and Memory-Efficient Training of Sequential Recommendation Models for Large Catalogs, arXiv 2509.09682v6, pp. 2–3](https://arxiv.org/pdf/2509.09682v6#page=2), 20 May 2026. Preprint consulted 21 December 2026 for training with sampled negatives under a memory constraint. No recommendation model was trained here.

[Targeted second reads](notes/ai-generated/second-binding/README.md), 21 December 2026. Sewon Min, Kenton Lee, Ming-Wei Chang, Kristina Toutanova and Hannaneh Hajishirzi, [Joint Passage Ranking for Diverse Multi-Answer Retrieval, arXiv 2104.08445v2, p. 1](https://arxiv.org/pdf/2104.08445v2#page=1), on complementary evidence. Linqing Liu, Minghan Li, Jimmy Lin, Sebastian Riedel and Pontus Stenetorp, [Query Expansion Using Contextual Clue Sampling with Language Models, arXiv 2210.07093v1, pp. 1–3](https://arxiv.org/pdf/2210.07093v1#page=3), on vocabulary mismatch. [Frozen inputs and scope](notes/ai-generated/second-binding/methods.md).

[Early reservation for both speakers](notes/ai-generated/early-binding/README.md), 21 December 2026. Ananto Nayan Bala, [What Survives Into Context, arXiv 2607.00725v1, p. 1](https://arxiv.org/pdf/2607.00725v1#page=1), separating retrieved evidence from evidence retained under a budget. Yifan Wang, Xinkui Lin, Yongxiu Xu, Shen Gao, Ruochen Yang, Kun Huang, Yubin Wang, Jie Wu, Wei Liu, Jian Luan, Hongbo Xu and Shuo Shang, [Where to Look and What to Use, arXiv 2609.07093v2, p. 1](https://arxiv.org/pdf/2609.07093v2#page=1), on locating fragments inside retrieved sessions. Both are used as preprints. [Protocol and frozen inputs](notes/ai-generated/early-binding/methods.md).

[Independent clue searches and one graph hop](notes/ai-generated/facet-paths/README.md), 21 December 2026. Yichen Liu, Chunfeng Yuan, Haowei Liu, Wenjuan Li, Zefeng Lin, Bing Li, Xu Chen and Weiming Hu, [Event-Centric Memory with Query-Aware Graph Augmentation for Long-Term Conversational Agents, arXiv 2610.11920v1, p. 5](https://arxiv.org/pdf/2610.11920v1#page=5), on retrieval by event attributes and links to prior states. Sean MacAvaney, Nicola Tonellotto and Craig Macdonald, [Adaptive Re-Ranking with a Corpus Graph, arXiv 2208.08942v1, p. 2](https://arxiv.org/pdf/2208.08942v1#page=2), on expanding through neighbors during ranking. Sources consulted as arXiv versions. [Methods and prior inputs](notes/ai-generated/facet-paths/methods.md).

[Weighted agreement and displacement](notes/ai-generated/weighted-paths/README.md), 21 December 2026. Ananto Nayan Bala, [What Survives Into Context, arXiv 2607.00725v1, p. 5](https://arxiv.org/pdf/2607.00725v1#page=5), on isolating evidence selection at fixed budget. Chi-Jen Wu and Jerry Chun-Wei Lin, [Retrieval-Augmented Memory Is Not Enough, arXiv 2612.28115v1, p. 1](https://arxiv.org/pdf/2612.28115v1#page=1), on the difference between rank and validity after supersession. Both consulted as preprints. [Software and inputs](notes/ai-generated/weighted-paths/methods.md).

[Protecting connected evidence across two pages](notes/ai-generated/joint-pages/README.md), 21 December 2026. Martin Pavlíček, Martin Kotyrba and Eva Volná, [When Does Structure Earn Its Cost? Graph Paths, Model-Guided Flat Search and the Judge in Multi-Hop Fact-Checking, arXiv 2612.21944v1, p. 2](https://arxiv.org/pdf/2612.21944v1#page=2), on distinguishing discovery of a bridge from retention in context. Nadezhda Chirkova, Thibault Formal, Vassilina Nikoulina and Stéphane Clinchant, [Provence, arXiv 2501.16214v1, p. 4](https://arxiv.org/pdf/2501.16214v1#page=4), on considering connected sentences during pruning. Both consulted as arXiv versions. [Inputs and checks](notes/ai-generated/joint-pages/methods.md).

[Unlimited evidence retrieval](notes/ai-generated/open-evidence/README.md), 21 December 2026. Daeyoung Roh and Donghee Han, [HALT: Verification-Aware Stopping for Retrieval-Augmented Search Agents, arXiv 2608.02009v1, p. 1](https://arxiv.org/pdf/2608.02009v1#page=1), on claim coverage and the gap between generated and supplied requirements. Vikas Yadav, Steven Bethard and Mihai Surdeanu, [Unsupervised Alignment-based Iterative Evidence Retrieval for Multi-hop Question Answering, arXiv 2005.01218v1, p. 1](https://arxiv.org/pdf/2005.01218v1#page=1), on uncovered terms and candidate answers. Both consulted as arXiv versions. [Inputs and procedure](notes/ai-generated/open-evidence/methods.md).

[Evidence between event mentions](notes/ai-generated/event-bridges/README.md), 21 December 2026. Shangze Li, Yanyu Yao, Derong Xu, Zhi Zheng and Tong Xu, [From Memory Hits to Answerable Evidence, arXiv 2610.23313v1, p. 2](https://arxiv.org/pdf/2610.23313v1#page=2), on distinguishing source selection from presentation. Sahil Sen, [Chronos, arXiv 2603.16862v1, p. 5](https://arxiv.org/pdf/2603.16862v1#page=5), on separate event ranges and conversation calendars. Both consulted as preprints. [Inputs and checks](notes/ai-generated/event-bridges/methods.md).

[Subject and two dates](notes/ai-generated/subject-clocks/README.md), 21 December 2026. Sahil Sen, [Chronos, arXiv 2603.16862v1, p. 5](https://arxiv.org/pdf/2603.16862v1#page=5), on event ranges and conversation calendars. Mohammad Tavakoli et al., [Beyond a Million Tokens, arXiv 2510.27246v2, p. 22](https://arxiv.org/pdf/2510.27246v2#page=22) and [p. 67](https://arxiv.org/pdf/2510.27246v2#page=67), on conversation construction and time anchors. Both consulted as preprints. [Frozen inputs and controls](notes/ai-generated/subject-clocks/methods.md).

[Matched retrieval volume](notes/ai-generated/matched-volume/README.md), 21 December 2026. Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga and Yu Su, [HippoRAG, arXiv 2405.14831v1, Appendix B, p. 21](https://arxiv.org/pdf/2405.14831v1#page=21), on distractor similarity. Yifan Wang et al., [Where to Look and What to Use, arXiv 2609.07093v2, p. 5](https://arxiv.org/pdf/2609.07093v2#page=5), on cross-session localization. Consulted these arXiv versions. [Frozen source, scoring and controls](notes/ai-generated/matched-volume/methods.md).

[Progressive evidence reads](notes/ai-generated/progressive-fields/README.md), 22 December 2026. Junli Liang et al., [SentGraph, arXiv 2601.03014v1, p. 1](https://arxiv.org/pdf/2601.03014v1#page=1), on connected evidence. Martin Pavlíček, Martin Kotyrba and Eva Volná, [When Does Structure Earn Its Cost?, arXiv 2612.21944v1, p. 3](https://arxiv.org/pdf/2612.21944v1#page=3), on flat and graph retrieval controls. Daeyoung Roh and Donghee Han, [HALT, arXiv 2608.02009v1, p. 3](https://arxiv.org/pdf/2608.02009v1#page=3), on cumulative evidence against separate claim requirements. Consulted these arXiv versions. [Inputs and checks](notes/ai-generated/progressive-fields/methods.md).
