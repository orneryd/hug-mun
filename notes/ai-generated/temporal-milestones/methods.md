# AI-generated methods · Local milestone attachment

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) dc09a0a · [Prior experiment](../temporal-ingest-luna/methods.md) af4d35c · [BEAM authors, splits, hashes and preparation](../beam-full/methods.md) · [Correction v1](../temporal-coverage/README.md)

## What changed

[Ingestion](../../../scripts/ledger-first/milestone.py) reads user turns only. Keep the first full civil date per report as in [deterministic date ingestion](../../../scripts/ledger-first/temporal_classify.py). Bind a nearby phrase of up to nine words to a day, deadline or reference anchor. Keep the conversation, turn, character offsets, original literal and report hash with each proposal. The local text can be a partial clause or a poor event label. Treat every attachment as tentative. A stated date in a plan does not certify that anything happened. A rejected or unmatched link leaves the old evidence intact.

Only explicit supported offsets produce derived dates. Calendar months, purpose phrases and task durations supply no exact offset. No cross-report identity or implicit immediately-following assumption. [Lean](../../../evidence/identity/Milestone.lean) validates the input shape and performs ordinal arithmetic in a separate field. Its [entry point](../../../evidence/identity/MilestoneMain.lean) processed the real proposals. The [axiom audit](milestone-axioms.txt) checks all nine theorems with the [existing checker](../../../evidence/identity/check_proofs.py) and [pinned Lean distribution](../ledger-identity/methods.md). Theorems concern typed inputs. They cannot certify English parsing, report truth, day conversion, storage, retrieval or model answers. [Offline tests](../../../scripts/ledger-first/test_milestone.py) cover synthetic calendar boundaries, scope, unsupported and disputed claims, targets and durations.

[Replay](../../../scripts/ledger-first/milestone_trial.py) consumes the prior deterministic NornicDB results. This reuses the same hybrid ranks, temporal constraints, NEXT_REPORT, asOf, ON ACCESS and promotion outcomes at d2c1d0f. No new database run or change to stored graph edges. The application joins hints by scope and turn after checking source hashes and date literals. Only the value displayed in a date header changes. Use the original [packer](../../../scripts/ledger-first/temporal_packets.py) for both arms. The original 200 packets and traces must reproduce byte for byte. Hints take space inside 16,000 characters and are omitted on truncated reports. Source-group coverage counts turns even if clipped. Five invalid mappings remain excluded only from that measure.

## Evaluation

Use the same [local models and evaluator](../temporal-ingest/methods.md) and [22-prompt selection](../../../scripts/ledger-first/temporal_evaluate.py) from 11 previously seen conversations. Three corrections change only grading. Score the same answers twice, reuse exact prompts by hash and compare whole-conversation bootstrap differences with 10,000 draws and seed 20261217. The selected sample and one completion per unique input limit inference. The [audit](../../../scripts/ledger-first/milestone_audit.py) checks the original controls and all grade associations. The Qwen 35B reader build and filename were checked, remote weights were not rehashed. Use the prior local Gemma alias for identical cache keys.

The [post hoc diagnostic](diagnostic-plan.md) manually pairs the meeting and deadline in the known failure. [Conditional.lean](../../../evidence/identity/Conditional.lean) evaluates two possible starts and proves that differing lags can preserve the same duration. The [five additional theorems](conditional-axioms.txt) keep the hypothetical result outside the exact-date field. No answers, scores or annotations change.

## Reproduction

Follow the linked prior methods for the private workspaces. Set prior to the saved af4d35c run, f to the ledger inputs workspace, b to BEAM, h to the BGE-M3 workspace, o to the correction overlay, lab to a fresh private directory, d to scripts/ledger-first and p to the suite Python. Use absolute paths, the pinned Lean 4.23.0 on PATH and the same local llama.cpp services, ports and key file as before. No hosted calls.

```sh
set -eu
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH"
sh evidence/identity/check-milestone.sh
"$p" -m unittest test_milestone test_temporal_trial
"$p" "$d/milestone.py" "$f" "$lab"
cp -R "$prior/answers" "$prior/grades" "$lab/"
"$p" "$d/milestone_trial.py" "$prior" "$lab" "$f" "$h"
for step in read coverage grade compare
do
  "$p" "$d/temporal_evaluate.py" "$step" "$lab" "$b" "$h" "$o" rules milestones
done
"$p" "$d/milestone_audit.py" "$lab" "$prior" "$b" "$o"
```

Raw conversations, model files and responses stay private. The public-sized tables contain counts, identifiers and hashes only.
