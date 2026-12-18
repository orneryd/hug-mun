# AI-generated methods · Luna date-role extension

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) df45b19 · [Prior study and data lineage](../temporal-ingest/methods.md) e763160 · [BEAM methods, authors and data](../beam-full/methods.md) · [Corrections v1](../temporal-coverage/README.md)

## Controlled change

Use the original 100 conversations and all 200 temporal reasoning questions, previously seen. Each arm ingests the same user messages. The [review dispatcher](../../../scripts/ledger-first/temporal_luna.py) reconstructed all 745 inputs and verified the Qwen prompt hashes against its cache before any paid call. The same first explicit date, current excerpt and optional earlier related excerpt enter the [classifier](../../../scripts/ledger-first/temporal_classify.py). No benchmark question, reference, source label or judge feedback enters ingestion. The four labels are occurrence (A), plan (B), report or reference (C) and unclear (D). These are retrieval hints. The remaining 3,521 dated reports use the original deterministic labels. The measurement parser and Lean gate outputs are frozen.

The first conversation ran alone, then up to six independent conversations ran concurrently. One unbatched request at a time per conversation in report order. GPT-6 Luna used the Responses API, default service tier, reasoning disabled, no stored response requested, at most 32 output tokens, default sampling. Qwen had constrained output and temperature zero. The provider and decoding differences preclude attributing results solely to model size. Using the [original serial code offline](../../../scripts/ledger-first/temporal_luna_check.py) reproduced all 100 Luna role files. For the controls we regenerated rules and reused recorded Qwen role decisions.

The [budgeted client](../../../scripts/beam-full/api.py) reserves estimates under a single SQLite transaction before dispatch. The [reconciliation](../../../scripts/ledger-first/temporal_luna_audit.py) checks response hashes, model, usage and meter status. [Standard short-context pricing](https://developers.openai.com/api/docs/pricing), accessed 18 December 2026, lists USD 0.10 per million input tokens and USD 0.50 per million output tokens. The meter conservatively uses USD 0.125 per million input tokens. No cached or written tokens were reported. [Usage](usage.json) excludes taxes and account adjustments. The bill has not been checked.

## Pairing and scoring

All three arms replayed the [same live NornicDB graph procedure](../../../evidence/accessprobe/retrieval_test.go) on release/v1.5.6 d2c1d0f, using the original cached keyword, dense and hybrid rankings, fresh in-memory stores, temporal report constraints, NEXT_REPORT links, asOf snapshot traversal, ON ACCESS and promotion. Both control [packets](../../../scripts/ledger-first/temporal_packets.py) and access trace files reproduced byte for byte. The [independent audit](../../../scripts/ledger-first/temporal_audit.py) verified all three arms. The snapshot describes stored reports. The graph has ordinary links across gaps and does not imply identity or valid time. No product changes.

[Coverage](coverage.csv) counts packets covering each cited event group. Three prompts have ambiguous source mappings and two lack usable mappings. The independent 59-question date diagnostic tests literal visibility only. The 16,000-character ceiling includes headers and role hints. Actual lengths vary. The [local evaluation](../../../scripts/ledger-first/temporal_evaluate.py) uses the same Qwen 35B reader and Gemma judge as the [prior run](../temporal-ingest/methods.md), with direct llama.cpp calls. Reader model filename and build checked, remote weights not rehashed. The local Gemma weights were downloaded again and matched the prior SHA-256. Scores are mock whole-answer points. No official evaluator, manuscript changes or external submission.

Correction v1 changes three labels and leaves inputs untouched. Each answer is reused across both versions. The 22 prompts cover two questions per conversation in the three affected conversations and conversations 2 and 4 per split. The panel is small and selected. The observed differences in [comparisons](comparisons.csv) use paired percentile intervals resampling whole conversations 10,000 times with seed 20261217. They exclude rerun variability. The [24 role judgments](role-check.csv) were recorded before Luna ran and are machine judgments only.

## Reproduction

Use absolute paths as in the [control study](../temporal-ingest/methods.md). Set CONTROL to the saved e763160 trial and L to a new private workspace with copies of its rules, qwen, answers, grades, stores, stores.csv and cases.json. Retain the original input hashes and pinned database module replacement. Use the same model servers. The live dispatcher is the only paid step, and requires explicit spending approval. Preserve its private meter and cache across restarts. Replaying an existing completed meter needs no new model calls.

```sh
set -eu
"$P" "$D/temporal_luna.py" "$F" "$L"
# With an authorized budget and an existing API key in the environment only
ALLOW_LUNA=yes "$P" "$D/temporal_luna.py" "$F" "$L" --live
"$P" "$D/temporal_luna_audit.py" "$F" "$L"
"$P" "$D/temporal_luna_check.py" serial "$F" "$L"
"$P" "$D/temporal_classify.py" "$F" "$L" rules
for arm in rules qwen luna
do
  "$P" "$D/temporal_packets.py" prepare "$L" "$H" "$F" "$arm"
  (cd evidence && HUG_MUN_PANEL="$L/$arm" go test -timeout 15m -count=1 -v -run '^TestMeasuredRecall$' ./accessprobe)
  "$P" "$D/temporal_packets.py" render "$L" "$H" "$F" "$arm"
  if [ "$arm" != luna ]; then
    cmp "$L/$arm/trace.csv" "$CONTROL/$arm/trace.csv"
    cmp "$L/$arm/packets.json" "$CONTROL/$arm/packets.json"
  fi
done
for step in coverage read grade compare
do
  "$P" "$D/temporal_evaluate.py" "$step" "$L" "$B" "$H" "$O" rules qwen luna
done
"$P" "$D/temporal_misses.py" "$L" "$B" "$H" rules qwen luna
"$P" "$D/temporal_audit.py" "$L" "$OLD" rules qwen luna
"$P" "$D/temporal_sample.py" "$L" notes/ai-generated/temporal-ingest rules qwen luna
"$P" "$D/temporal_luna_check.py" paired "$L"
```

The first local grading attempt stopped when a prior grade hash failed validation. llama.cpp defaulted to the new absolute weights path as its model alias. Reconstructing request identities confirmed the prior alias for both controls and the new alias for Luna. Two first-attempt grades were set aside. For exact reuse launch the judge with the prior alias using `--alias "$CONTROL/gemma-ledger.gguf"`, with the same verified file and build. Keep the original hash checks active.

Both set-aside grades matched the rerun. All 44 original control records, their packet hashes, per-arm coverage and traces matched the prior study. Across arms, 37 distinct grade inputs were retained, 33 from the previous study. The three new Luna packets concerned 100K conversation 1 questions 1 and 2 and conversation 2 question 2. All other Luna inputs matched the Qwen-assisted arm.
