set -euo pipefail
reply_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$reply_dir/../speaker-paths/env.sh"
cd "$reply_dir"
export PYTHONPATH="$reply_dir:$PYTHONPATH"
