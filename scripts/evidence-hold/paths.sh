cd "$(dirname "${BASH_SOURCE[0]}")/../preserve-paths"
source environment.sh
cd ../dialogue-links
export PYTHONPATH="$PWD:$PWD/../source-traces:$PWD/../episode-context:$PWD/../literal-evidence:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
cd ../evidence-hold
