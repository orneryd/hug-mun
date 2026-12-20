# AI-generated methods · Showing the source behind each event

Codex · 19 December 2026 · Local Qwen3.5 9B reader study · Independent review pending

## What changed

The [plan](plan.md) at ac0b39729d6215f31282b9fba6e9958605b4dbe3 froze the comparison. Hug-Mun [5408fd4](https://github.com/orneryd/hug-mun/tree/5408fd427cb1c8cbd7824d8bfb840d72d0e584d4/notes/ai-generated/temporal-attention-window) supplies the 16,000-character, 24-turn joint selections. See [ranking, inputs and corrections](../temporal-attention-window/methods.md), [data and license](../beam-full/methods.md), [local model inventory](../model-matrix/methods.md) and [fictional reports](../temporal-agreement/routes-plan.md). No new retrieval, training, database write or paid inference.

The [reader](../../../scripts/ledger-first/source_reader.py) supplies the original question and two proposed events in question order, including missing slots. Each event carries a conversation-local turn number, actor, action, object, time role, condition and date where available. Missing years stay empty. Include an absolute day difference only when both dates are complete. The linked arm adds only the selected user passages keyed by turn number. Two events can share one passage. Never include other search results, assistant replies or reference annotations in these prompts.

The [source audit](../../../scripts/ledger-first/source_reader_audit.py) validates all 440 request hashes against regenerated inputs and checks verbatim containment against the original user turns in the hashed Parquet files. Of 378 proposals, 234 have an action and 18 have a classified time role. There are 369 within-question excerpts from 358 distinct turns. Only ten equal an entire stripped user turn. The other excerpts reflect the existing trailing marker removal, trimming and 1,000-character cap. No retrieval expansion. [Audit](provenance.csv) · [Input sizes](sizes.csv)

## Scoring

One serial local generation per arm per question or report, order alternating by pair. A fresh message list each time, with server prefix reuse possible. Temperature zero, seed 20261219, thinking off, grammar-constrained replies, ten generated tokens maximum, 8,192-token server context. Cap system plus user content at 16,000 characters per arm before template framing. Matching ceilings leave unequal input lengths. The experiment cannot isolate the effect of more text from its relevance.

The [offline evaluator](../../../scripts/ledger-first/source_reader_score.py) checks the prediction seal and input hashes before opening labels. Use the same outputs for both rubric versions. [Strict](../../../scripts/ledger-first/hint_duration.py) accepts 121 day/week labels. [Expanded](../../../scripts/ledger-first/qualified_follow.py) also accepts 29 with different introductory phrasing. Compare the integer against whole days. U counts as withheld and misses the item. A numeric match can occur without selecting both annotated passages and compatible dates. Missing a reference match does not rule out alternative evidence. The dated breakdown is exploratory. [Paired intervals](../../../scripts/ledger-first/competing_audit.py) resample conversations 10,000 times with seed 20261218. No multiplicity correction or held-out data.

The fictional control uses the [extracted maneuver](../../../scripts/ledger-first/activity_fields.py) and report ID in both arms. The linked arm includes the full fictional text. Reuse each response at receipt and final review since the reader sees only that report. [Movement checks](../../../scripts/ledger-first/dial_score.py) separate direct witnesses and relays. [Vehicle joins](../temporal-attention-window/results/vehicles.csv) are frozen and cannot change in this experiment.

## Reproduction

On macOS arm64, Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, HTTPX 0.29.0, llama.cpp b11669-620d2225c. Model file SHA-256 `d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43`, upstream revision unknown. The server ignored 15 unused block 32 tensors including nextn and disabled idle slot caching. Both arms used the same loaded instance. With the [window experiment](../temporal-attention-window/methods.md) private snapshots, set S to scratch, W to the window run, L to a fresh private output directory and MODEL to the verified file. Start this loopback-only server in a separate terminal.

```sh
llama-server -m "$MODEL" --host 127.0.0.1 --port 19236 -np 1 -c 8192 --reasoning off --no-webui --cache-ram 0
```

From the repository root, with assertions enabled, reproduce inputs and predictions. Only resume an interrupted run with the same binary and weights. New generations can differ across hardware. For offline scoring of the recorded predictions, copy predictions.csv from the study into the new directory in place of running source_reader.py.

```sh
set -eu
umask 077
d=scripts/ledger-first
n=notes/ai-generated
mkdir "$L"
python3 "$d/source_reader_audit.py" "$S" "$n" "$L"
python3 "$d/source_reader.py" "$S" "$n" "$L"
python3 "$d/source_reader_score.py" "$S" "$n" "$L" "$W/corrected" "$n/temporal-source-links/seal.csv"
```

The final command intentionally requires a match to the published seal. Separately seal any materially different replication before evaluating it.

## Filtering follow-up

After observing the primary outcomes, [651e328](filter-plan.md) fixed one [word check and two comparisons](../../../scripts/ledger-first/source_reader_filter.py) with no new inference. One shared stem unique to each side need not establish the correct actor or date. Agreement between two readings by the same model is correlated. The fictional literal check relies on the narrow maneuver vocabulary already in the deterministic field. It cannot recover unrecognized maneuvers.

```sh
python3 "$d/source_reader_filter.py" "$S" "$n" "$L" "$n/temporal-source-links/seal.csv"
```
