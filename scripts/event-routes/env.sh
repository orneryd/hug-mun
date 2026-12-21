set -euo pipefail
route_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$route_dir/../event-review/env.sh"
cd "$route_dir"
export PYTHONPATH="$route_dir:$PYTHONPATH"
