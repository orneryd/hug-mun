set -euo pipefail
stop_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$stop_root/../reply-spans/env.sh"
cd "$stop_root"
export PYTHONPATH="$stop_root:$PYTHONPATH"
