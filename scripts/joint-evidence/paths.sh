# Run from scripts/joint-evidence.
export PYTHONPATH="$PWD/../revision-groups"
for name in report-bridge action-index source-space measure-paths missing-fields assertion-links event-budget statement-rank claim-paths find-prior ledger-first;do
    export PYTHONPATH="$PYTHONPATH:$PWD/../$name"
done
