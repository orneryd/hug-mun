# AI-generated study · Does BEAM supply calendar dates?

Codex · 17 December 2026 · Exploratory · Independent review pending

**The question often names the events and leaves their dates in the conversation.** A parser that waits for a day in the prompt misses this pattern. Three reviewed records also penalized exact elapsed times in our [earlier Luna run](../beam-full/scores.csv). We prepared separate local corrections. No scores were changed.

## Coverage

The [BEAM paper](https://arxiv.org/pdf/2510.27246#page=5) by Mohammad Tavakoli et al., ICLR 2026, §§2.3–2.4, describes human screening for support and consistency. It also intentionally includes abstention. A target answer can be valid without being the only defensible reading. The [previous 400 prompts](../measure-bindings/README.md) were ordering and updates. Temporal reasoning has its own 200 prompts.

[Census](coverage.csv) · [Counting code](../../../scripts/ledger-first/date_coverage.py) · [Pinned data, versions, checksums and rights](../beam-full/methods.md). Links checked 17 December 2026.

| Family | Prompts | One usable day | Two different endpoints | Neither |
|---|---:|---:|---:|---:|
| Ordering | 200 | 0 | 20 | 180 |
| Updates | 200 | 1 | 0 | 199 |
| Temporal reasoning | 200 | 1 | 0 | 199 |

The single-day rate was 1/200 versus 1/400. That small difference has little practical value. Among temporal prompts, 59/200 had at least two distinct dates parsed from the separate time-point annotations. All 59 had neither a single day nor a usable range in the prompt.

Exploratory follow-up after counting, using only the original dataset. Among those 59, 36 had every parsed date literally in the union of uniquely identified cited user messages, 17 had some, five had none and one lacked unambiguous source mapping. The ordinary parser also matched all dates in 36 cases. We did not inspect assistant replies for this count. A literal match can refer to the wrong event. Relative language, omitted years and parser gaps can hide real support. This does not estimate how many questions are answerable. The two duration calculation labels cover 191/200 temporal probes. Duration and the validity of a measurement on a particular day are separate tests.

## Local corrections v1

The [correction script](../../../scripts/beam-full/temporal_overlay.py) builds a new set of question records using the two original CC BY-SA 4.0 datasets credited above. The local adaptations retain that license. This is an unofficial sensitivity analysis. Original files, questions, conversation IDs, source pointers and scores remain intact. The original evaluator [reads the rubric](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/run_evaluation.py#L12-L76). Changing only the answer field would leave that behavior intact.

Temporal question numbers start at one within the conversation. Subtract the earlier civil date from the later one, excluding the start. We checked the event descriptions in the user messages and compared the results with the cached answers, their SHA-256 values in the [score file](../beam-full/scores.csv) and the saved judge explanations. This was a targeted machine review after seeing the labels. No independent reviewer has adjudicated the changes.

| Split, conversation, question | User IDs | Source dates | Original answer / duration rubric | Exact elapsed time | Earlier Luna credit for duration |
|---|---|---|---|---|---:|
| 100K, 1, 1 | 2, 0 | 2024-01-15 to 2024-03-15 | 4 weeks / 8 weeks | 60 days, or 8 weeks and 4 days | 0.5/1 |
| 1M, 18, 2 | 264, 584 | 2024-02-28 to 2024-04-15 | 46 days / 46 days | 47 days | 0/1 |
| 10M, 3, 2 | 13798, 15794 | 2025-01-21 to 2025-02-01 | 11 days / 12 days | 11 days | 0/1 |

The first item concerns scheduled completion and deployment. Eight whole weeks is a possible rounded answer. We clarified precision because the judge discounted the four remaining days. The second spans leap day. For both we replaced the answer, calculation and duration criterion. On the third, testing and deployment start dates support the existing answer and calculation. Only the duration criterion changed. The judge separately withheld date-range credit despite both dates appearing in the answer. We left that criterion unchanged. All three cached durations match the exact intervals. No judge was rerun and no corrected overall score is inferred.

**Review queue, unchanged.** For 1M, 12, 1 the annotated dates imply 124 elapsed days instead of 123, but user message 22 omits the deadline year. For 1M, 22, 1 the painting example mixes elapsed and inclusive counts. For 1M, 10, 1 the reference puts the exam before study began while the rubric asks for a positive duration. These cases need adjudication. This review is incomplete and cannot establish a dataset error rate.

## Next comparison

Use the original temporal questions before creating more. Freeze the repaired deterministic importer, then compare it with unbatched Qwen and Luna proposing the same fields from the same turns and prior history. Hide the questions, time points, corrections and source IDs during ingestion. Require a source span, subject, metric, unit including denominator, event role, report time, effective time and uncertainty where applicable. Keep plans, observations, attempts, outcomes and corrections separate. Validate proposals with the same deterministic rules. Access frequency can prioritize review. It cannot verify truth.

Measure both endpoints tied to the intended events before comparing final answers. Trace hybrid lookup, temporal constraints, gap traversal, snapshot visibility, ON ACCESS and promotion. Include with- and without-promotion runs from identical fresh state. Distinguish ordinary report links from native edge-to-edge support. Hold the reader, local judge and 16,000-character limit fixed. Compare original and corrected scoring separately on the same saved outputs. Treat these cases as development data. Reserve a separate unseen extension for same-name entities, unit changes, retroactive corrections and unknown intervals. No hosted trial has been authorized for this phase.

## Reproduction

Use Python 3.12.16 and [dependencies](../../../scripts/beam-full/requirements.txt). From Hug-Mun, set BEAM_ROOT to the original private run directory containing sources and data. The [integration check](../../../scripts/beam-full/test_temporal_overlay.py) generates the new copy and compares all 2,000 records with the original run. Use a new destination on each run. Only the original conversations are needed for ingestion.

```sh
python scripts/ledger-first/date_coverage.py "$BEAM_ROOT/sources" > scratch/date-coverage.csv
diff notes/ai-generated/temporal-coverage/coverage.csv scratch/date-coverage.csv
python scripts/beam-full/test_temporal_overlay.py "$BEAM_ROOT" scratch/beam-temporal-v1
```

## Scope fixed before counting

Use the [pinned BEAM files and checksums](../beam-full/methods.md) across all four sizes. Inspect all 2,000 prompts once with the [same date parser](../../../scripts/ledger-first/semantic_time.py) as [the prior replay](../measure-bindings/README.md) at Hug-Mun 2c765d3. No exclusions. Predict more of the 200 temporal prompts have a usable single day than in the 400 ordering and update prompts. Count prompts with single days, distinct endpoint pairs and neither. Separately count temporal prompts with two or more distinct parsed days across their annotated time points. Compare those with question text alone. An annotation is an offline diagnostic, never input to ingestion or retrieval. A failed parse is inconclusive. These are census counts of a fixed version, without sampling or model inference. No scoring, system change, paid calls or token budget. One example inspected before counting is already known to have inconsistent labels.
