set -euo pipefail
topic_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$topic_root/../evidence-stop/env.sh"
cd "$topic_root"
export PYTHONPATH="$topic_root:$PYTHONPATH"
