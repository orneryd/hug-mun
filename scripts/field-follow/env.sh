set -euo pipefail
follow=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$follow/../value-owner/env.sh"
cd "$follow"
export PYTHONPATH="$follow:$PYTHONPATH"
