set -euo pipefail
owner=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$owner/../requested-slot/env.sh"
cd "$owner"
export PYTHONPATH="$owner:$PYTHONPATH"
