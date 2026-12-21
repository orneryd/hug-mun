set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$here/../evidence-rows/env.sh"
cd "$here"
export PYTHONPATH="$here:$PYTHONPATH"
