set -euo pipefail
review_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$review_root/../event-delivery/env.sh"
cd "$review_root"
export PYTHONPATH="$review_root:$PYTHONPATH"
