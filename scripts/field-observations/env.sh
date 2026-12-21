set -euo pipefail
observations=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$observations/../action-rows/env.sh"
cd "$observations"
export PYTHONPATH="$observations:$observations/../measure-paths:$observations/../missing-fields:$PYTHONPATH"
export PYTHONPATH="$PYTHONPATH:$observations/../evidence-hold"
