set -euo pipefail
delta_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$delta_root/../request-links/env.sh"
cd "$delta_root"
export PYTHONPATH="$delta_root:$PYTHONPATH"
