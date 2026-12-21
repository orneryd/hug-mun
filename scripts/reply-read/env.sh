set -euo pipefail
reply=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$reply/../source-cursor/env.sh"
cd "$reply"
export PYTHONPATH="$reply:$PYTHONPATH"
