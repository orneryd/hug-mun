set -euo pipefail
bridge_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$bridge_dir/../mention-units/env.sh"
cd "$bridge_dir"
export PYTHONPATH="$bridge_dir:$PYTHONPATH"
