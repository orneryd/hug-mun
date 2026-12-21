set -euo pipefail
span_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$span_root/../reply-read/env.sh"
cd "$span_root"
export PYTHONPATH="$span_root:$PYTHONPATH"
