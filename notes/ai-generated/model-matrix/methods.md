# AI-generated methods and sources
Codex · 17 December 2026 · Synthetic development study · Independent review pending

## Question

Which changes correctness more, replacing the model that records events or the one that answers questions? Does software that selects the relevant dates help a weaker reader more? The unit is a history, with six correlated answers each. Compare model configurations. The sample cannot identify a causal effect of parameter count.

Michaël Roynard’s [BEAM Typed-Routing Pilot, report header and methodology](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/results/REPORT.md) used Gemma 4 26B A4B in LM Studio at temperature zero. This study uses that family with a different runtime and known quantization. Roynard did not run this experiment. His embeddings, dataset, oracle routing and grading do not carry over.

## What was measured

Ten synthetic histories each contain eight reports about the speaker’s bike or lamp. Labels and a separately worked answer key were produced by the same investigator. The questions ask about each object on day 7 known by day 9, day 3 known by day 5 and day 3 known by day 9. Five states and unknown are allowed. None of the 60 reference answers is unknown. Real ambiguity, open-domain extraction and unknown-state recall remain untested.

Each writer sees the same 80 texts in a single shuffled request. It receives no dates, labels, grouping, questions or conversation IDs. The application supplies subject scope and both dates, rejects a revision without a prior matching slot and holds a duplicate unless marked as a correction. A corrected state takes effect on its original event day and becomes visible on the day the correction arrives. This is a closed vocabulary test with no quote validation or authorization benchmark. Nothing is written to a shared database.

All four conditions run in isolated embedded [NornicDB at 107565b](https://github.com/orneryd/NornicDB/blob/107565b9c99006d86f0f89094585d97872577d6a/pkg/nornicdb/db_admin.go#L242) stores by classifier. The harness uses [temporal.epoch](https://github.com/orneryd/NornicDB/blob/107565b9c99006d86f0f89094585d97872577d6a/pkg/cypher/schema_constraint_requirement.go#L185) to constrain revision intervals by slot and effective intervals by snapshot and item. It deliberately attempts one conflicting revision in each store. A Python replay checks the Cypher results independently. The application builds snapshot boundaries from accepted claims. Each target/cutoff pair uses one Cypher traversal through VERSION, with output grouped per history. All readers get the same six named questions per history.

| Condition | Input to the reader |
|---|---|
| Report order | Accepted classified claims ordered by recording time, including superseded reports |
| Event order | Same rows sorted by effective day |
| Known by date | One visible revision per slot for each knowledge cutoff |
| State on date | Only the interval containing the target day at that cutoff |

Reader fields are compared literally to the reference. Direct lookup takes the latest visible effective state without another model. Knowledge filtering and date selection change context length and structure as well as computational work. The last arm transfers most reasoning to the application and database. All arms share constraint checks. There is no constraint-off comparison, native historical transaction replay, native edge-to-edge join, embedding retrieval, Bifrost or plugin test. No claim that these effects require a new storage primitive.

## Controls and changes

1. Two initial model responses lost report boundaries. They remain in the local pilot directory. One schema key per report fixed alignment. No frontier request used this format pilot.
2. The first 36 cells used compact strings. A malformed six-letter string costs all six answers. Several local responses had the wrong length. Preserve these scores separately.
3. The exploratory keyed study reuses the same classifications, accepts a comma between two well-formed facts, and uses named per-question answers with enumerated states. It also spells out items and date fields. Changes are bundled, so reader differences between formats cannot be assigned to one fix. A list-valued statistics cache key failed on the first bootstrap run. Converting it to a tuple and testing with known effects allowed scoring the unchanged observations.
4. Add Radeon to the keyed study, then freeze all control cells before a single extension with Astra. Never regenerate an existing cell. Reuse byte-identical requests within a model, including between writers with identical accepted histories. Nominal cells are weighted equally, including duplicates. Bootstrap paired differences over histories, 10,000 resamples with seed 20261217. These descriptive 95% percentile intervals omit model sampling, prompt selection and population uncertainty.
5. Apply a correction-scope heuristic to saved predictions offline. Test it against deliberately constructed counterexamples. Do not promote the heuristic or replace the original results.

## Environment

Local Mac M2 Max, 32 GB, macOS 26.5.1, Python 3.14.7 and Go 1.27.4 for the embedded probe. [llama.cpp](https://github.com/ggml-org/llama.cpp/commit/620d2225c) build 11669 on Metal, one slot, 12288 context, two CPU threads, temperature zero, seed 20261217, reasoning off. The remote Radeon server reported build b13145-efa8709c5, one slot. The requested model was qwen4-35b-a3b with thinking disabled. A legacy alias appeared in responses. The loaded path and both file hashes identify the actual weights. Prefix caches could be warm. Local output limit 1800 tokens. All models were given the same task and required states. Serving and reasoning settings differ.

| Checkpoint | SHA-256 |
|---|---|
| Qwen_Qwen3.5-9B-Q4_K_M.gguf, existing local file, upstream revision unknown | d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43 |
| [Unsloth Gemma 4 26B A4B IT UD-Q4_K_M](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF/blob/c099eb48e663fd284577b04978a94ffccb261841/gemma-4-26B-A4B-it-UD-Q4_K_M.gguf) | f2c28b3dc4776931ac6f879e11f203dec637ea0f14267a86ec8f6165f63f293f |
| Qwen4-35B-A3B-GSQ-RCO-Q2_K_XL part 1, existing server file, upstream revision unknown | d9cbd138cc3ac566cf890318d1a619a09869d290c3bafcedf3e1294bd19d1ae1 |
| Same, part 2 | 537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e |

OpenAI Responses API, [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) Flex and [GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) Standard, low reasoning effort, storage disabled, 3200 maximum output tokens, strict JSON schema. Mutable model aliases. Cost estimates use returned token counts and [OpenAI pricing](https://developers.openai.com/api/docs/pricing) including cache writes and reads, accessed 17 December 2026. Actual invoiced amounts can differ.
