set -euo pipefail
clauses_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$clauses_dir/../bound-reader/env.sh"
cd "$clauses_dir"
export PYTHONPATH="$clauses_dir:$PYTHONPATH:$clauses_dir/../parent-paths"
