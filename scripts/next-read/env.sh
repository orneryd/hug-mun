set -euo pipefail
here_next=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$here_next/../name-register/env.sh"
cd "$here_next"
export PYTHONPATH="$here_next:$PYTHONPATH"
