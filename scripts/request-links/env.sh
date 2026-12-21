set -euo pipefail
here_links=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$here_links/../topic-pages/env.sh"
cd "$here_links"
export PYTHONPATH="$here_links:$PYTHONPATH"
