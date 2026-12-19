# AI-generated methods · Joint activities, times and evidence

Codex · 18 December 2026 · Exposed development panels · Independent review pending

[Findings](README.md) · [Pre-run comparison](protocol.md) 92bf6b8 · [Exploratory literal comparison](literal-plan.md) f016ced. Local sources inspected 18 December 2026. The [single-date baseline](../temporal-roles/methods.md) at 7f8ca48 supplies the scope, source mappings, control keys and previous decisions. Reuse its [BEAM and BEAM-10M provenance, licenses and hashes](../beam-full/methods.md) and the [three-edit sensitivity overlay](../temporal-coverage/README.md). Derived annotations retain CC BY-SA 4.0. Neither source dataset changed. The [fictional fixture](../temporal-agreement/methods.md) supplies reports, aliases, tracks, times and authored truth. No real police data entered this study.

## What changed

[Joint request builder](../../../scripts/ledger-first/group_dates.py) · [Literal representation](../../../scripts/ledger-first/group_words.py) · [Projection](../../../scripts/ledger-first/group_panel.py)

Process the same 2,547 recognized BEAM dates and 46 controls. Within each turn, collect consecutive marked dates until the next would exceed four dates or 64 tokens from the first. Use the intersection of their prior windows (up to 129 tokens), with independent D1–D4 date markers. No question, key, calendar value or reference identity is included. The candidate universe comes from the earlier retrieval union. This tests local groups and can truncate long statements. No cross-turn event resolution.

The [group counts](numbered/groups.csv) give 576 jointly processed mentions in 261 groups, 260 distinct requests per version. For 2,017 singletons reuse frozen pointers. Each date gets two slots. Pointers can cite eligible tokens up to 23 positions from that date. Map back into the old date-specific coordinate system before running the same [lexical predicates](../../../scripts/ledger-first/role_rules.py). The output has an activity head, action, evidence cue and time link, each a single word or missing. A phrase is represented by pointers to words. Unrestricted quote spans are outside this trial.

Numbered uses input positions. Literal uses unnumbered words and a constrained source vocabulary. A repeated choice in the eligible window maps to missing. Archive only enum indexes for BEAM. [Numbered predictions](numbered/predictions/) and [literal predictions](literal/predictions/) retain request hashes. Presentation, prompt and output schema change together. Neither comparison isolates the effect of indexing alone.

## Temporal decisions

[Seven Lean theorems](../../../evidence/identity/JointTime.lean) · [Axiom check](joint-time.txt) · [Python tests](../../../scripts/ledger-first/test_group_dates.py)

An exact action in one group cannot be approved for two distinct date markers sharing the entire event, action, cue and link signature. This assumes each proposal sees its group and the lexical flags are correct. A non-occurrence constraint cannot challenge ownership through this rule. Any accepted role must already satisfy the earlier policy. An observation minute must have a citation, equal its parsed support and be no later than receipt. Missing support cannot be replaced with receipt. In the clock model values are minute plus one, with zero for missing.

Compared executable Lean to Python on 5,186 slots per version, 20 clock decisions per version, 250 clock combinations and adversarial ownership cases. Rechecked the earlier time-role, optional-hint and date-selection policies. The [numbered](numbered/ownership.csv) and [literal](literal/ownership.csv) ownership gates blocked zero natural proposals. The broader [cue diagnostic](numbered/diagnostic.csv) counts the same event head, cue and role at different mentions within a turn even when action or link differs. Reuse may be legitimate. A decrease does not establish accuracy. The new proof cannot explain the observed score difference.

Fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) databases enforced epoch constraints on source-local role histories. [Role ingestion](../../../scripts/ledger-first/role_panel.py) checked each readback. The [diagnostic path](../../../scripts/ledger-first/role_clauses.py) initially attempted a repeated schedule claim from both output slots for one mention. NornicDB rejected the overlap. Both paths now share [one per-snapshot reduction](../../../scripts/ledger-first/role_epochs.py), preserving the first evidence set for identical event, role and origin with matching date and tick. A disagreement fails validation. One redundant slot collapsed per version. Original pointers remain available. No NornicDB source change.

## Evaluation

[Paired comparisons](../../../scripts/ledger-first/group_compare.py) · [Selection](../../../scripts/ledger-first/hint_panel.py) · [Score contract](../../../scripts/ledger-first/role_score.py)

Files use plain for passages, prior for raw hints and constrained for checked hints. The 200-question panel and 16,000-character cap are unchanged. All candidate IDs, order and plain payloads matched the previous experiment. The maximum selection input was 9,243 characters numbered and 8,917 literal. No overflow. Reuse exact selection requests. Of 427 distinct numbered requests, 288 were cached. Of 429 literal requests, 302 were cached, including earlier numbered outputs. The experiments are paired and correlated. No new reader or judge. The interval uses 10,000 conversation-level bootstrap draws, seed 20261218. Five unmapped questions are excluded from the 195-pair measure. The 12-case calendar intersection requires full dates for every method and a simple exact label. Day compatibility elsewhere permits a missing year. Historical lost_previous in control tables refers to the earlier optional-hints labels.

[Fictional dispatch runner](../../../scripts/ledger-first/group_dispatch.py) · [Earlier reports](../temporal-agreement/reports.csv) · [Route policy](../../../scripts/ledger-first/agreement_routes.py)

Reread each fictional report independently with the receipt minute. Ask for the original five fields plus activity, cited time word and receipt. Parse the cited clock or relative minute locally. Require an activity pointer and matching receipt. A word position does not establish semantic correctness. For instance r15 selected “near” in the literal run. Record checked sightings and receipts as separate roles, then read them back before applying the same route filter. Only references known at receipt enter the immediate view. Final uses all six reference sightings. A unique candidate remains hypothetical. Grade 20 fields per attribute including one unknown time and 18 firsthand reports for linkage. Replays of the earlier timeline must match exactly. The two relays do not count as independent support. Related sightings, small sample and authored routes preclude operational inference.

## Reproduction

[Usage](usage.csv) · [Offline runner](../../../scripts/ledger-first/replay-joint-time.sh)

GPT-6 Luna via Responses, default service tier, storage disabled, reasoning none, no seed or sampling overrides. Up to 20 independent requests in flight. Maximum generation of 160 tokens per date in each joint request, 160 per fictional report and 40 per selection. The context ceiling applies to selection, and generation allowances differ from the earlier 144-token independent extraction. All 826 new calls succeeded, estimated USD 0.200337 at the [repository meter rates](../../../scripts/beam-full/api.py), under USD 2. No additional charges for replay. Actual billing and service weights cannot be verified offline.

Apple silicon macOS, Go 1.27.4 in the evidence module, Python 3.12.16, Lean 4.23.0, Ruff 0.17.7. With the [prior private snapshots](../temporal-roles/methods.md) and lean on PATH, run the following from the repository root. The runner rebuilds the probe and verifies saved tables for both versions. The linker reported a duplicate Objective-C library.

```bash
bash scripts/ledger-first/replay-joint-time.sh "$(mktemp -d)/study"
```
