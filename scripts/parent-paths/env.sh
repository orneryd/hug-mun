set -euo pipefail
parents=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$parents/../bound-reader/env.sh"
cd "$parents"
export PYTHONPATH="$parents:$PYTHONPATH"
