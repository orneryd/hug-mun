# AI-generated pilot · Can Luna recover missed events?

Codex · 17 December 2026 · Synthetic examples · Independent review pending

**GPT-6 Luna recovered 11 of 12 facts missed by the rules in this sample.** Use it to propose events for review. Require a quote and keep source identity, caller permissions, time and conflict handling under application control.

| First 24 messages | Exact messages | Correct facts | Missing | Extra |
|---|---:|---:|---:|---:|
| Existing grammar | 15/24 | 7/19 | 12 | 0 |
| Luna proposals | 23/24 | 18/19 | 1 | 0 |
| Quote and subject checks | 23/24 | 18/19 | 1 | 0 |
| Rules plus checked proposals | 23/24 | 18/19 | 1 | 0 |

[Paired results](comparison.csv) · [Synthetic messages](inputs.json) · [Frozen expectations](gold.json). Same prompt and hand-built vocabulary across one batch. Nine examples required no facts. The authoring agent wrote the labels and prompt. This is a design test, without independent generalization evidence.

**A disputed label.** We expected “being fixed” for “My bike is at the shop for repairs right now.” The model withheld it. Being at a shop does not establish that repairs started. Keep the original score and consider separate custody and work-status tracks.

## History and source identity

A separate set of ten [synthetic history messages](history.json) paraphrases the earlier bike example. The old nine queries check owner, effective date, knowledge date and evidence. Each arm used its own temporary store on orneryd/NornicDB [107565b9](https://github.com/orneryd/NornicDB/commit/107565b9c99006d86f0f89094585d97872577d6a), stock embedded Cypher, Go 1.27.4, Darwin arm64. This was direct API extraction followed by local validation, separate from the authenticated Bifrost path. No production graph changed.

| History input | Right state | Right state and source |
|---|---:|---:|
| Rules alone | 3/9 | 2/9 |
| Checked proposals only | 9/9 | 9/9 |
| Rules first, then append inferred facts | 9/9 | 6/9 |
| Preserve original clause positions | 9/9 | 9/9 |

[Graph results](graph.csv) · [Frozen protocol](protocol.md) · [Checked fixture](source_bound.cypher).

On the first report the rules recognized the lamp and missed the surrounding bike facts. Appending proposals put the lamp first and changed the evidence references. The last arm is a post hoc fix tested against the same saved response. Preserve original clause positions, including held fragments. For this fixture only one fact can occupy a clause key. A general implementation needs an independent event ID and one or more source spans per fact.

Luna offered “It is fixed.” as evidence of a bike repair. The verifier rejected that quote because it did not identify the item. An overlapping claim and an unattached correction were also withheld. Exact quote matching cannot establish semantic correctness. No model text is executed as Cypher. Only known state and item values are serialized into the earlier grammar. Numeric day values and owner come from the synthetic harness.

## Cost and limits

One OpenAI [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) Responses API request, [Flex](https://developers.openai.com/api/docs/guides/flex-processing), reasoning none, strict JSON schema, store false, 4,800 output cap. [Usage](usage.json) reports 958 input tokens, 932 output, zero cache and reasoning tokens. At [OpenAI’s listed Flex rates](https://developers.openai.com/api/docs/pricing) of USD 0.05 and 0.25 per million tokens, the estimate is USD 0.0002809 before any account adjustments. Rates checked 17 December 2026. Alias returned without a dated snapshot. The API received only the synthetic text, numeric positions, schema and instructions. The API did not receive BEAM data, the manuscript, labels, original identifiers or owner and date fields. No official benchmark or production cost extrapolation.

## Replay

Use Python 3.10+ to run `python3 scripts/luna-ingestion/check.py` offline. It verifies the original synthetic payload digest and repeats scoring from [saved proposals](response.json) without a new inference call. The recorded request is in [request.py](../../../scripts/luna-ingestion/request.py). The graph fixture generator and query are from Hug-Mun fb6498e91b54a925f8ededf6c52c9dc3f8d0e74c. The local ZIP includes the Go probe and earlier generator. In a separate scratch copy of the kit set KIT to that folder and CORE to the pinned NornicDB source directory.

```sh
cd "$CORE"
GOWORK=off go build -tags noui,nolocalllm -mod=readonly -o "$KIT/probe" "$KIT/replay/probe.go"
cd "$KIT"
python3 graph.py ./probe reproduced.csv
cmp graph.csv reproduced.csv
```

The graph runner checks expected failures too. A nonzero probe result is required for each imperfect control. No retuning on this example. Next compare multiple event spans on untouched, independently labeled data and measure false accepted assertions separately.
