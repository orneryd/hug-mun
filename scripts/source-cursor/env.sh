set -euo pipefail
cursor=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$cursor/../field-follow/env.sh"
cd "$cursor"
export PYTHONPATH="$cursor:$PYTHONPATH"
