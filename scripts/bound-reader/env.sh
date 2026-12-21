set -euo pipefail
bound=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$bound/../chain-reader/env.sh"
cd "$bound"
export PYTHONPATH="$bound:$PYTHONPATH"
