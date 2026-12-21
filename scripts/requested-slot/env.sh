set -euo pipefail
slotdir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$slotdir/../distinct-evidence/env.sh"
cd "$slotdir"
export PYTHONPATH="$slotdir:$PYTHONPATH"
