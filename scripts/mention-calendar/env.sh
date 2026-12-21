set -euo pipefail
home_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$home_dir/../question-clauses/env.sh"
cd "$home_dir"
export PYTHONPATH="$home_dir:$PYTHONPATH"
