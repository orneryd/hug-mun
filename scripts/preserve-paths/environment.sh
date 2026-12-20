# Source from scripts/preserve-paths.
source ../joint-evidence/paths.sh
export PYTHONPATH="$PWD:$PWD/../path-admission:$PWD/../event-equivalence:$PWD/../beam-full:$PWD/../chain-gaps:$PWD/../next-question:$PWD/../clarify:$PWD/../joint-evidence:$PYTHONPATH"
notes="$(cd ../.. && pwd)/notes/ai-generated"
study="$notes/preserve-paths"
