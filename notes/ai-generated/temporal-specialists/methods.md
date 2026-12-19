# AI-generated methods · Separate passes and report citations

Codex · 18 December 2026 · Exposed development panels · Independent review pending

[Findings](README.md) · [Frozen plan](protocol.md) f479f46 · [Previous joint study](../temporal-joint-roles/methods.md) 56770ac. Reused the [BEAM and BEAM-10M source pins, splits, licenses and checksums](../beam-full/methods.md), [single-date mappings](../temporal-roles/methods.md), [three rubric edits](../temporal-coverage/README.md) and [fictional fixture and route definitions](../temporal-agreement/methods.md). Local sources inspected 18 December 2026. Derived BEAM annotations retain CC BY-SA 4.0. No original data edits or real reports.

## Comparison

[Requests](../../../scripts/ledger-first/specialist_extract.py) · [Join](../../../scripts/ledger-first/specialist_join.py) · [Codes](predictions/) · [Reader](../../../scripts/ledger-first/hint_panel.py)

GPT-6 Luna through Responses, default tier, no storage, reasoning none, no seed or sampling overrides. Up to 20 unrelated calls in flight. Each request contains one window or one fictional report. Three independent prompts read identical source text without sibling responses, questions, answers or truth IDs. Identical request bytes share results. Use two slots per date and exact word choices. Save schema indexes and integer fields. An incomplete output gives no fields. No retries for these abstentions. The original passages remain available.

Reused 2,547 recognized BEAM date mentions and 46 controls. Within each turn, group at most four dates spanning up to 64 tokens. Intersect their windows, at most 129 tokens, masking dates. Eligible words are within 23 tokens of each marker. A repeated word maps to missing. The identity pass names an actor and event head, activity identifies a cue, and time assigns status and a linking word. All three propose the action. Join on the unique combination of window, date marker and action position. A missing action or duplicate key prevents that join. Store actor separately for analysis. The frozen selector uses event, action, cue, link and status. A joined key alone cannot establish who acted.

The full arm changes extraction everywhere. The multi arm changes only 576 mentions in 261 multi-date groups, retaining the earlier 2,017 singleton readings. The earlier joint baseline also reused those numbered singleton readings. The full arm thus changes singleton presentation as well as prompts and schema. The trial cannot isolate model attention. Plain uses passages only. Prior adds joined provisional hints. Constrained adds hints passing the [existing role checks](../../../scripts/ledger-first/role_rules.py) and [date ownership check](../../../scripts/ledger-first/group_panel.py). The latter [blocked zero additional proposals](full/ownership.csv). Phrase meanings, cross-turn identity and causal relations are outside the proof.

Fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) instances used the [activity key, epoch constraint, role index and readback](../../../scripts/ledger-first/role_epochs.py) for each projection. BEAM event keys combine conversation, turn and event-head position. [Role counts](full/relations.csv) are partitioned by the first failing test in order of anchor, support, then remaining conditions. Successful storage does not establish real-world occurrence. No database source changes.

## Evaluation and checks

[Selection results](full/scores.csv) · [Multi-date results](multi/scores.csv) · [Paired comparison](../../../scripts/ledger-first/group_compare.py) · [Elapsed days](../../../scripts/ledger-first/hint_duration.py)

All arms retained the same candidate IDs, order, plain payloads, 2,628 candidate appearances, 16,000-character selection limit and 40 output tokens per selection. Peak new packet size was 8,548 characters. No overflow. Reuse matched payloads from the previous single-date and joint arms, then from the full arm for multi. See [full reuse](full/reuse.csv) and [multi reuse](multi/reuse.csv). Neither selection nor extraction saw the overlay. All questions and 1,997 other probes were unchanged. The overlay affects three rubric entries. No new answer generation or judge calls.

Both sources must match mapped turns. Month and day must agree, years must agree when both supplied. Of 195 mapped pairs, 150 have two readable reference dates. The arithmetic comparison takes absolute elapsed days between two complete Gregorian dates on the intersection of comparable questions across all arms. It requires an exact day or week rubric. Pair differences use 10,000 conversation-cluster bootstrap draws with seed 20261218 and percentile bounds. No multiple-comparison adjustment. The 20 inspected BEAM dates and fictional cases are small diagnostics. No held-out claims.

[Dispatch](../../../scripts/ledger-first/specialist_dispatch.py) reuses the same 20 report texts, receipt times and fictional map. Identity supplies tag and color, activity supplies word, place and origin, time supplies claimed and cited observation time and receipt. Recombine by report and receipt rather than by vehicle. A unique activity pointer and clock cue, correct receipt, matching parsed time and no future observation are required for a positive minute. Zero represents missing in Lean, actual minutes are offset by one. A word such as “At” can pass the pointer test without being a meaningful activity. [Route scoring](../../../scripts/ledger-first/agreement_routes.py) uses tag compatibility and feasible travel within one minute of the observation against reference sightings available at receipt and later. Color and predicted origin do not drive the route score. The authored key excludes relays during scoring. In the [substitution table](full/swaps.csv), joint denotes the combined fields before checking the clock.

[Lean](../../../evidence/identity/PassJoin.lean) · [Axioms](pass-join.txt) · [Tests](../../../scripts/ledger-first/test_specialists.py). Eight theorems cover key membership, uniqueness, positive keys, permutation, unrelated keys, duplicate identity, foreign sources and clock support. The input positions, text interpretation and independent source metadata are assumptions. Python agreed with executable Lean on 5,186 join decisions, four sets of 20 clock checks and 864 adversarial key combinations. Rechecked the earlier role, time and selection rules.

[Post-run audit](../../../scripts/ledger-first/specialist_audit.py) counts hints on selected passages and inspects predicted external links. Two additional theorems require a distinct earlier report and an explicit mention for a retained link. The executable policy checked 18 proposed external links across baseline and full plus eight synthetic combinations. A mentioned ID is necessary under this policy and insufficient to establish a quotation. Equal receipt times abstain. No rescoring or changes to primary decisions.

## Resources and replay

[New usage](usage.csv) · [Previous joint usage](../temporal-joint-roles/usage.csv) · [Singleton comparison](singleton-usage.csv) · [Private meter aggregation](../../../scripts/ledger-first/specialist_usage.py)

Per date the generation caps were 56, 40 and 64 tokens respectively, totaling the joint limit of 160. Per fictional report they were 74, 48 and 38. The earlier singleton cap was 144. The largest observed combined singleton output was 139 tokens. Matching 2,010 distinct singleton payloads to their prior private meter and adding 260 prior literal multi-date calls gives 2,676,803 input tokens. The new passage passes consumed 4,039,397 (+51%) including controls. Source context limits stayed fixed. Aggregate inference cost increased.

The [repository meter](../../../scripts/beam-full/api.py) estimates USD 0.71887225 across 7,231 new calls under the USD 2 stop. Of 6,870 extraction requests, 64 activity responses and one identity response were incomplete at their caps. All 361 fresh selection requests completed. The first local decode stopped on the valid unknown minute of −1 after saving the responses. [Integer validation](../../../scripts/ledger-first/group_words.py) now checks the declared enum while string indexes remain nonnegative. Replayed saved responses without new extraction calls. Actual billing and service weights are unverified.

Apple silicon macOS, Python 3.12.16, Go 1.27.4, Lean 4.23.0, Ruff 0.17.7. With the [private snapshots](../temporal-roles/methods.md), Python environment and Lean on PATH, run both commands at the repository root. [New runner](../../../scripts/ledger-first/replay-specialists.sh) and [previous runner](../../../scripts/ledger-first/replay-joint-time.sh) build the pinned probe, verify the overlay and compare saved tables offline. Usage requires private meters. The linker warned about a duplicate Objective-C library.

```bash
bash scripts/ledger-first/replay-specialists.sh "$(mktemp -d)/study"
bash scripts/ledger-first/replay-joint-time.sh "$(mktemp -d)/baseline"
```
