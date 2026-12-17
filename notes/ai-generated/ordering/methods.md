# AI-generated methods · Conversation sections

Codex · 17 December 2026 · Local exploratory analysis · Independent review pending

## Sources and extraction

- [Tavakoli et al., Beyond a Million Tokens](https://arxiv.org/abs/2510.27246), [BEAM data](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data), accessed 17 December 2026, using chat and probing_questions.event_ordering. The source dataset is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The adapted numeric files under inputs/ and derived result tables are supplied under that same license. Original dialogue, answer text and model weights are omitted.
- Input SHA-256 for 500K is `af05921c979355038e1761b7cde3d2dd713200dd3071b278de0200f6c7f30122`. For 1M it is `41b5acbbb55a586b1305514ef9d9fb03365d9b3331b598a1c2dd7603d93ef533`.
- Each thread has ten sections, corresponding to the ten lists under chat in the source file. Positions index the original encounter order of user messages. They are independent of dates mentioned in the text. Results concern transcript evidence, not the order of real-world events.
- The 500K selector inherits the previous study’s frozen scores and database-ordered messages. The 1M selector uses a fresh, conversation-scoped [Hug-Mun retrieval run](https://github.com/orneryd/hug-mun/blob/dd09d0f0164376dde050a28327f496c057047ab1/evidence/recall/main.go) (functions compare and run) with [NornicDB a9ac4314e](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda), Go 1.27.4 on macOS arm64, GOMAXPROCS=4 and build tags noui,nolocalllm. The 500K scores predate the vector memory changes. The [earlier comparison](../data/memory-runs.csv) found identical rankings across the corresponding builds. The fresh run built new temporary indexes for original and stemmed text. The OS file cache was uncontrolled. No absolute between-split difference is attributed to a single factor.
- [Roynard’s keyword function](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/router.py) supplied the stop list in the original workspace. Apply SQLite FTS5 Porter normalization to the keyword query and documents. Form a union of the top 40 normalized keyword, normalized hybrid and vector results per question. Use [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) mean-pooled normalized embeddings and the [MS MARCO reranker](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a) over full question and passage pairs, CPU ONNX Runtime 1.24.4, tokenizers 0.22.2, NumPy 2.4.4, 256-token truncation, pyarrow 26.0.1. Break score ties by stable message key. All compared arms within each split share the ranked positions.
- The budget covers selected evidence text and two separator characters per message. It excludes indexing, the initial search, instructions, metadata and generation. No new answer model was run. The selection and scoring replay needs only Python 3.10+ and the numeric fixtures.

## Replay

From the Hug-Mun or archive root, run `python3 scripts/ordering/replay.py`. This checks the study hashes, runs the unit tests and rebuilds the three tables from frozen rankings. It does not rerun search, embedding or reranking. The following commands perform the table comparison manually in a new output directory.

```sh
python3 -m unittest discover -s scripts/ordering
out=$(mktemp -d)
python3 scripts/ordering/score.py "$out"
python3 scripts/ordering/diagnose.py "$out"
for f in summary.csv by-question.csv diagnostic.csv; do
  cmp "$out/$f" "notes/ai-generated/ordering/$f" || exit 1
done
```

Each inputs row contains per-message costs, section sizes and a ranked list of positions. The separate references file contains a thread code, an ambiguity flag, and nested groups of alternative cited IDs, each represented by all possible positions. All choices are built before the scorer loads references. The by-question row number follows event-question order within that split, starting at one.

Rows labeled unique exclude entire threads that reused numeric IDs. Rows labeled lower require all positions for a matched ID, while upper accepts any position. They bound the score of each arm separately. Differences of these bounds do not bound the paired effect. No missing reference is treated as a hit. The stricter all_ids measure requires every listed ID in every group. The main measure requires one per group.

A zero-width percentile interval when no paired outcomes change describes a degenerate resample. It is not proof of equivalence. A secondary alternative selected on 500K is subject to winner selection bias. No adjustment for multiple secondary tests or superiority claim is made.

## Optional source check

With pyarrow installed and the two original Parquet files downloaded from the pinned dataset, replace the paths below and run these commands. The validator verifies the source checksum before parsing and compares the complete user message costs, section lengths and source references for all questions. It does not verify model scores.

```sh
python3 scripts/ordering/check_source.py 500K /path/to/500K.parquet
python3 scripts/ordering/check_source.py 1M /path/to/1M.parquet
```

The initial 1M extraction stopped on repeated IDs before evaluation. The retry kept every message using section-qualified keys for repeats, preserved source order and mapped each reference to all possible positions. The question text and reference answers are absent from the replay. For dictionary annotations each value is a group. For list annotations each item is a group, with scalar IDs treated as singletons. References may be shared across groups.

The [diagnostic](diagnostic.csv) counts groups with a selected message but no member anywhere in the ranked pool. Both selection rules can reach outside that pool using transcript positions. The budget check chooses the shortest message in each group, breaking ties by source position and charging each message once. It is a feasibility check with the answer key, unavailable to the actual search.
