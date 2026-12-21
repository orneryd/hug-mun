set -euo pipefail
hop_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$hop_dir/../next-read/env.sh"
cd "$hop_dir"
export PYTHONPATH="$hop_dir:$PYTHONPATH"
