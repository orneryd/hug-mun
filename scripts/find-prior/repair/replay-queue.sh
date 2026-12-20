#!/bin/bash
# Use the find-prior run directory built with both experimental PRs.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 GOWORK=off GOMAXPROCS=1
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../../.." && pwd)
pub="$root/notes/ai-generated/review-queue"
old=${1:?absolute find-prior run directory}
out=${2:?new absolute output directory}
[[ "$old" == /* && "$out" == /* ]]
mkdir "$out"
cd "$root/evidence"
args=(-mod=readonly -modfile="$old/run.mod" -tags noui,nolocalllm)
files=("$code/main.go" "$code/main_test.go" "$code/queue_test.go" "$code/transaction_test.go" "$code/atomic_test.go")
export QUEUE_TEST="$out/queue.test"
go test "${args[@]}" -count=1 -run 'Test(CandidatePeriod|SurvivingSegment|LateGap|InterruptedDecision|InterruptedStale|InterruptedLateAddition|TransactionalAdmission|UntrustedGap|LostIntake|StaleReceipt)$' "${files[@]}"
go vet "${args[@]}" "${files[@]}"
go test "${args[@]}" -race -c -o "$QUEUE_TEST" "${files[@]}"
"$QUEUE_TEST" -test.run 'Test(CandidatePeriod|SurvivingSegment|LateGap|InterruptedDecision|InterruptedStale|InterruptedLateAddition|TransactionalAdmission|UntrustedGap|LostIntake|StaleReceipt)$'
python3 "$code/queue.py" "$code/queue.sh" "$out/stream" "${3:-$pub}"
for name in binary segments;do
    cmp "$pub/$name.csv" "$out/stream/$name/review/results.csv"
done
for name in yes no;do
    cmp "$pub/$name.csv" "$out/stream/$name/results.csv"
done
cd identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/ReviewQueue.olean" ReviewQueue.lean
lean -DwarningAsError=true CheckReviewQueue.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" ReviewQueue ReviewQueue 8
lean -DwarningAsError=true -o "$out/AtomicReview.olean" AtomicReview.lean
lean -DwarningAsError=true CheckAtomicReview.lean > "$out/atomic.txt"
python3 check_proofs.py "$out/atomic.txt" AtomicReview AtomicReview 4
lean -DwarningAsError=true -o "$out/ReviewIntake.olean" ReviewIntake.lean
lean -DwarningAsError=true CheckReviewIntake.lean > "$out/intake.txt"
python3 check_proofs.py "$out/intake.txt" ReviewIntake ReviewIntake 5
echo "Four review streams matched and seventeen theorems checked."
