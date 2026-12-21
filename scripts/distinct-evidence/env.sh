set -euo pipefail
distinct=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$distinct/../entity-hops/env.sh"
cd "$distinct"
export PYTHONPATH="$distinct:$PYTHONPATH"
