# AI-generated methods · Event descriptions in keyword search

Codex · 17 December 2026 · Exploratory · Independent review pending

## Inputs and scope

We used the [BEAM data revision](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data) from [Tavakoli et al.](https://arxiv.org/abs/2510.27246), accessed 17 December 2026. Numeric derivatives retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See the [original methods](../ordering/methods.md) for file hashes, group definitions, repeated ID rules, [Michaël Roynard’s keyword function](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/router.py) and model revisions. These are independent Hug-Mun results on previously examined questions.

The [section experiment](../scoped/methods.md) supplied the unchanged whole-conversation hybrid and vector lists. We rebuilt both keyword indexes using the same user messages, section labels, query terms and Porter analyzer. Both arms used the same pinned [NornicDB revision](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda). We issued one live top-40 keyword search per arm and reused two frozen top-40 channels. All variants remained within the question’s conversation. Section labels are experimental filters, not access controls.

## Extraction

[extract.py](../../../scripts/events/extract.py) uses spaCy 3.8.21 with Explosion’s [en_core_web_sm 3.8.0](https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0), accessed 17 December 2026. The parser reads each message separately. It selects up to two sentences with a verb or root auxiliary. It favors dates, places, past participles or past tense, and explicit subjects. It retains up to 40 source tokens, prioritizing modifiers, predicates, dates and places over subjects, objects and details. It records the message key and character offsets. No qualifying sentence means the original message is indexed.

The keyword index receives these words in source order, without the role names. Neither query text nor evaluation references inform extraction. The experiment tests compression and term weighting. It cannot introduce synonyms, resolve pronouns, prove that an event happened or reliably distinguish an intention from an observation.

[prepare.py](../../../scripts/events/prepare.py) checks every selected span, source sentence, message ID, reconstructed string and baseline Porter representation. A matching substring only proves provenance. In the synthetic example “I did not meet Ada in London,” the parser kept the negation but tagged Ada as a place. In the passive example, the flight was the grammatical subject of cancellation. These fields are fallible search cues. The reader receives the original messages.

## Matching and scoring

[experiment.py](../../../scripts/events/experiment.py) interleaves channels by rank, removes duplicate messages, and truncates both sides to the smaller union for each question. The shared MS MARCO model scores original passages. Identical pairs use cached logits and additional pairs run locally. The ordering study’s selector charges all original characters plus two separators per message. It skips oversized turns. The section-opening strategy also reaches unranked messages.

The main outcome requires one cited message per group in the matched pool. The every-ID outcome is stricter. Conversation bootstrap intervals use 20,000 draws with seed 20261217 and preserve both questions in each conversation. Exact sign tests on the main outcome exclude tied conversations. Zero informative pairs cannot establish equivalence. Four 1M conversations reused message IDs. The primary 1M analysis omits those conversations and sensitivity views include them with strict or permissive matching.

[Timing](timing.csv) is keyword search only, full text first and extracts second, fresh temporary stores, no query warmup, uncontrolled OS cache and other tasks on the machine. Both retrieval runs were CPU-profiled with Go 1.27.4 on macOS arm64. [Extraction time](extraction.csv) covers parsing and writing records in concurrent processes, excluding model setup. Character and term counts describe the indexed text. They do not measure database size, throughput or end-to-end latency.

## Replay

Run `python3 scripts/events/replay.py` at the root with Python 3.10+. This checks study files and the preceding section replay, then recomputes scores from the frozen numeric channel hits and reranker order. The [manifest](SHA256SUMS) covers the new code, records and tables. The offline replay does not parse conversations or run models.

For a new run, use the authorized raw inputs described in the preceding studies. The previous split directory supplies input.json, stem.json, sections.json and logits.json. The section run directory supplies scores.json. Run in an isolated checkout per new study to keep frozen results intact. Use a work directory named 500K or 1M. The original corpus, per-message extracts and model files are excluded from the package.

```sh
uv venv --python 3.12 .venv
uv pip install -r scripts/events/parser-requirements.txt
.venv/bin/python scripts/events/check_parser.py
sh scripts/events/build.sh "$absolute_binary"
.venv/bin/python scripts/events/extract.py "$previous/input.json" "$work/records.jsonl"
python3 scripts/events/prepare.py "$previous" "$work"
(cd "$work" && GOMAXPROCS=3 nice -n 5 "$absolute_binary" <request.json >search.log 2>&1)
"$onnx_python" scripts/events/freeze_events.py "$work" "$previous" "$section_run" "$cross_model"
```

The fixed-depth vectorless query originally omitted the first keyword representation. A failing synthetic test reproduced this before the study. [The experimental patch](../../../scripts/events/keyword-pair.patch) adds the missing channel and its regression test. The build script applies it only to a temporary copy and verifies both source hashes. This preserves the exact code pinned by the previous study.
