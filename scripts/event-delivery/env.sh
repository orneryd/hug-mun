set -euo pipefail
here_events=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$here_events/../reply-delta/env.sh"
cd "$here_events"
export PYTHONPATH="$here_events:$PYTHONPATH"
