set -euo pipefail
units_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$units_dir/../clause-paths/env.sh"
cd "$units_dir"
export PYTHONPATH="$units_dir:$PYTHONPATH"
