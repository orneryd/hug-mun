set -euo pipefail
register=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$register/../word-bridges/env.sh"
cd "$register"
export PYTHONPATH="$register:$PYTHONPATH"
