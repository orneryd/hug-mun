set -euo pipefail
action_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$action_dir/../mention-calendar/env.sh"
cd "$action_dir"
export PYTHONPATH="$action_dir:$action_dir/../topic-query:$PYTHONPATH"
