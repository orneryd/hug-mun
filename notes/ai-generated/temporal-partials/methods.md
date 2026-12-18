# AI-generated methods · Partial event evidence

Codex · 18 December 2026 · Previously inspected temporal questions · Independent review pending

[Protocol](protocol.md) 1b69fdf before inference. [Matching design](matching-plan.md) d2f7ef9 after date checks. [Exploratory retention](retention-plan.md) e77fc52 after scoring. The detail fallback, error breakdown and retention results are descriptive. Prior [source versions, rights and hashes](../beam-full/methods.md), [100 conversations and ingestion pool](../temporal-assertions/methods.md), [hybrid lists](../temporal-independent/methods.md), [baseline](../temporal-frames/methods.md) at 9b2b0a2 and [local grading corrections](../temporal-coverage/README.md) apply.

## Inference

[Runner](../../../scripts/ledger-first/field_luna.py) · [Frame prompt](../../../scripts/ledger-first/frame_infer.py) · [Date prompt](../../../scripts/ledger-first/frame_dates.py) · [Filtered outputs](predictions/) · [Fingerprints](manifest.csv)

Used the same system and user texts as the archived local Qwen 3.5 9B Q4_K_M run. GPT-6 Luna used the Responses API, default tier, reasoning none and storage disabled. Six concurrent isolated requests. The date limit was 16 output tokens and the frame limit was 64. No grammar, temperature or seed override for Luna. Qwen used grammar, seed 20261218 and temperature zero. These are system comparisons. This single run does not isolate model size.

One fresh call per distinct payload. All 1,967 succeeded, with 592,215 input and 41,742 output tokens and zero cached input tokens. [Meter](../../../scripts/beam-full/api.py) estimate USD 0.094897875 using 0.125 and 0.50 dollars per million tokens, respectively. Cap USD 2. No paid grading. The snapshot identifier returned was gpt-6-luna. Exact service weights are unknown.

The 314 strings are preselected direct month/day forms. Compare each proposal with the literal canonical spelling. Frequency counts reuse one proposal per spelling. No generated year enters the ledger. Calendar extraction remains independent of model output. The frame run covered 1,330 assertions (1,323 distinct payloads) frozen before 332 question fragments (330 distinct). One malformed Luna statement output was blanked. All requests were matched by input hash. Invalid readings abstain. Private raw responses, source text, offsets and model files stay outside Git.

## Field rules

[Policy](../../../scripts/ledger-first/field_history.py) · [Lean](../../../evidence/identity/FieldHistory.lean) · [Controls](../../../scripts/ledger-first/test_field_history.py)

Each slot identifies a conversation, event, expected or observed track and field. Keep eligible reports through the requested tick. For each origin, retain only the latest version. A blank withdraws support. No support gives unknown. One distinct value gives stated, or verified if at least two distinct origins support it. Disagreement gives conflict. The caller must supply correct bindings, trustworthy independent origin labels, valid values and an ordered revision sequence per origin and field. A correction must name the origin it supersedes. These assumptions are material. Two different turn numbers alone do not establish independence.

Twelve theorems cover scope, cutoffs, unrelated updates, provenance, supersession, withdrawal, agreement, disagreement and traceability. They concern the mathematical rule. They do not establish correct language interpretation, genuine independence, calendar consistency across slots or equivalence of all implementations. The [axiom inventory](field-history.txt) passes the repository checker. Python and executable Lean agreed on 360 generated cases, 27 visit snapshots and 43,480 native field reads including repeat views and empty slots. The visit fixture uses manually supplied identities. The native track contains observed-action candidates only.

## Retrieval

[Trial](../../../scripts/ledger-first/field_trial.py) · [Cypher](../../../scripts/ledger-first/shared_frame.py) · [Ingestion](ingest.csv) · [Field counts](coverage.csv)

Reuse the frozen selector for whole frames. For partials, require a grounded first-person past-action reading and matching source stem. The source clause must pass the direct action gates. The earlier importer can independently supply a neighboring date. Retain valid nonoverlapping role groups for search only. The subject, verb and status are grounded as a group. The day, month and year are checked against the supporting span. Unattested role suggestions count as unknown for verification. Each native assertion has its own event key. Local ticks reflect span order within a single report. The first-span comparison conditions on a known earlier binding and uses the same model proposal. It is a retrospective ablation.

Six isolated embedded NornicDB instances used the [pinned module](../../../evidence/go.mod) a9ac4314e082. Python resolves field history and materializes snapshots. Cypher filters by scope, subject, verb, status and ranked turns. Check returned IDs against Python. Require all requested non-grammar stems, literal numeric tokens and no conflicting known role assignments. Promote only one matching turn. Otherwise retain hybrid order. Combined arms fall back to the previous detail ranking. Whole versus partial also changes the matching rule. First versus full isolates the added span.

Cross-turn search requires the same core and day/month, compatible years, a shared alphabetic content stem outside dates and one earlier candidate. Both reports must be ranked and visible. The [audit](audit.csv) found one mapped position per model with both sides of a potential link visible before query compatibility. Neither model had a usable link after filtering. Of 35 neighboring records, Qwen accepted 27 and Luna 29. For Luna, six mapped sides ranked a neighbor, two matched its core, zero matched its details. No cross-report fact was promoted.

## Scoring and limitations

[Scorer](../../../scripts/ledger-first/field_score.py) · [Decisions with matches or changed choices](decisions.csv) · [Error audit](../../../scripts/ledger-first/field_audit.py)

After freezing predictions, compare the first turn to BEAM's cited turn sets. Both-first requires both ordered positions to match, possibly within one turn. Of 200 questions, 34 unsplit questions stay in the evaluation. Three ambiguous and two missing mappings are excluded only from source scoring. Each arm keeps the same candidates, up to 24 per side, with 301/390 mapped hits anywhere. Source labels are proxies for relevance. [Scores](scores.csv) include paired 95% percentile intervals on percentage-point changes versus details using 10,000 conversation resamples with seed 20261218. An identical choice vector produces a zero interval on this sample.

The original and corrected-v1 panels differ only on three rubric inputs. Checked all 200 reader and evidence hashes and the [archived answer credits](../temporal-compounds/revised/credit.csv). The chronological packet limit remains 16,000 Unicode characters. [Reused](../temporal-compounds/methods.md) 199 Luna answers, one direct calculation and prior local Gemma grades. No new answer generation or official BEAM scoring.

[Missing positions](missing.csv) use a raw date pattern. [Exploratory retention](../../../scripts/ledger-first/field_retain.py) freezes calendar-valid day offsets for every user turn before joining labels. Unknown years stay zero. [16,068 mentions](offsets.csv) include 11,521 without years. Count appearances across 7,776 ranked slots, including repeats across questions. Compare coverage against the old pool with the same resampling procedure. The gain was 58.7 percentage points (95% interval 52.3 to 64.9). This exploratory measure does not require that the detected date belongs to the requested event. No ranking changes were made from this audit.

## Replay

Use the [previous environment and scratch dependencies](../temporal-frames/methods.md), including the frozen temporal-frames-v1 panel and ledger-first-2026-12-17 inputs. The [offline runner](../../../scripts/ledger-first/replay-field-history.sh) bypasses live inference.

```bash
bash scripts/ledger-first/replay-field-history.sh "$(mktemp -d)/study"
```

The clean rebuild passed 14 focused tests and reproduced all 12 tables and the theorem inventory. The linker warned about a duplicate Objective-C library. No production Go code or human manuscript changed.
