# AI-generated methods · Speech and independent date fields

Codex · 19 December 2026 · Exposed development data · Independent review pending

[Study](README.md) · [Frozen protocol](protocol.md) 2417560 · [Earlier answer experiment](../temporal-answer-gate/methods.md) 841f71a · [Three-pass provenance and usage](../temporal-specialists/methods.md). Local sources inspected 19 December 2026. Reused [BEAM and BEAM-10M versions, splits, hashes and licenses](../beam-full/methods.md), the [three-edit rubric sensitivity view](../temporal-coverage/README.md) and [fictional reports and track definitions](../temporal-agreement/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No source changes, real reports, new inference or grading charges.

## Evaluation design

[Panel](../../../scripts/ledger-first/speech_panel.py) · [Provisional annotations](review.csv) · [Scoring](../../../scripts/ledger-first/speech_score.py)

Freeze the 124 no-role positions among prior successful provisional pairs. They are 124 distinct mention IDs from 53 conversations. The source and calendar match used to select them makes this a conditional analysis. It cannot estimate performance across unseen questions.

Freeze the primary classifier at f45606c before review. Codex labeled all 124 target windows in digest order without the question, actual date values, case IDs or new predictions in the review display. Save classifications at 4699492 before running the classifier. Prior exposure to some cases and a single reviewer who authored the rules limit independence. O denotes a reported occurrence, P a plan or schedule, D a deadline, N denial or withdrawal and U unclear, including some bounds. Embedded assertions require interpretation. These coarse labels do not identify the intended action, actor or question semantics. Treat as exploratory. Do not use these labels to train, classify or retrieve.

A recovery requires exact agreement on O, P or D. A predicted O outside O counts as unsupported, including U. An accepted recovery must also pass the unchanged [answer checks](../../../scripts/ledger-first/answer_gate.py). Report full and partial separately. [Conversation bootstrap](../../../scripts/ledger-first/frame_score.py) uses 10,000 draws, seed 20261218 and percentile bounds. Role recoveries were 21.0% (95% interval 13.0–29.9) for fields and 16.1% (9.2–24.2) for agreement. Intervals omit annotation error and selection bias. On the 124 cases the stricter rule recovered only two of 33 observed events. Its other classification error was a missed occurrence labeled as a plan. On the [46 synthetic dates and 20 spot checks](results/checks.csv), evaluate occurrence separately with the existing authored and machine labels.

## Implementation

[Segmentation and policy](../../../scripts/ledger-first/speech_roles.py) · [Ingestion and dispatch](../../../scripts/ledger-first/speech_trial.py) · [Role trace](results/roles.csv)

Rebuild the earlier pipeline from saved GPT-6 Luna outputs. No new model prompts. Apply deterministic segmentation to all 2,533 indexed mentions before assigning new roles. Use only the existing 29-token masked windows. Leave the prior 129-token ingestion allowance, selector inputs, 16,000-character limit, ordering, 2,628 appearances per arm and choices intact. A real deployment could change retrieval when different annotations are indexed. This test isolates the effect after fixing candidates and nominations.

The splitter retains token offsets, separates trailing questions and selected changes of subject, and carries question and conditional context conservatively. Split reuses the prior validated hints and lexical checks on the shorter span with a question and uncertainty veto. Fields instead classifies directly from the segmented text with a small event lexicon and time links. The comparison changes both cue recognition and reliance on earlier hints. Only one primary role can be emitted per mention. Unknown names, actions and years have independent zero sentinels. An actor pointer is a token hypothesis. A qualification can block an exact occurrence while preserving the literal date and other proposed fields. Month and day remain on the original record. A leap year is used only to test the validity of a yearless month/day. Missing years never supply ordinal dates. No cross-turn year completion was attempted.

Write accepted roles to fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) instances with [epoch constraints and exact readback](../../../scripts/ledger-first/role_epochs.py). The trace stores positions and flags separately from accepted database roles. The original [answer procedure](../../../scripts/ledger-first/answer_trial.py) checks the selected ID against all eligible alternatives in the same pool. Both rubric views share [frozen predictions](results/frozen.csv).

[Exploratory checks](sensitivity.md) were declared at 4da8678 after the primary results. Agreement allows O only if the split policy also classified an occurrence, retaining the field classifier's plans and deadlines. Agreement concerns the broad role only. Both policies see the same report. All 1,200 initial endpoint-pair decisions, 2,533 initial role rows and 40 primary route results matched after adding this check. The [extended rubric parser](../../../scripts/ledger-first/speech_calendar.py) changes only the introductory wording accepted for exact numeric day or week labels. No fuzzy matching, new answers or edited rubrics. Original and corrected-v1 supplied the same target for the single answer.

For fictional dispatch, scope uncertainty and negation to individual sentences before checking tag positions. Separate observation time from receipt. Preserve the previous one-minute tolerance and all [travel checks](../../../scripts/ledger-first/agreement_routes.py). Two sightings used approximate times. The first time audit treated an earlier-only cue as stated. Corrected that metadata for r20 using the missing parsed minute. The original route already withheld the answer. The exploratory variant separates specific trailing unreadability statements from a positive tag fragment. All 20 reports entered ingestion. Exclude the two relays only for scoring. These are correlated observations of three tracks, insufficient for operational claims.

## Formal checks and replay

[Nine theorems](../../../evidence/identity/SpeechRole.lean) · [Axiom report](speech-role.txt) · [Tests](../../../scripts/ledger-first/test_speech_roles.py) · [Runner](../../../scripts/ledger-first/replay-speech.sh)

Lean checks that promotion requires local evidence without a question, denial or uncertainty. An observed role requires an action pointer and excludes intent, deadline and qualified timing flags. Missing years cannot be complete. Actor and year changes leave role promotion unchanged. Uncertain inputs retain their original fields. Agreement can only withhold, and accepted occurrences require the second vote. These theorems assume correct flags and valid calendar inputs. They do not prove English comprehension, actor identity or the database implementation. The executable checks cover indexed records, the 46 controls, 1,536 flag combinations, the prior answer policy and both route variants.

Apple silicon macOS, Python 3.12.16, Lean 4.23.0, Go 1.27.4, Ruff 0.17.7. With the [previous private snapshots](../temporal-answer-gate/methods.md) and tools on PATH, run from the repository root. The linker reported a duplicate Objective-C library.

```bash
bash scripts/ledger-first/replay-speech.sh "$(mktemp -d)/study"
```
