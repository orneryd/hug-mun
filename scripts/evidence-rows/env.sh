set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOWORK=off GOMAXPROCS=3
cd "$(dirname "${BASH_SOURCE[0]}")"
src=$PWD
source ../entity-memory/env.sh
cd "$src"
export PYTHONPATH="$src:$entity:$PYTHONPATH"
