#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
source "$dir/../entity-hops/env.sh"
s=$1 w=$2 out=$3 py=$4
mkdir -p "$out"
"$py" "$dir/admit.py" "$s" "$w" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 groups/*.json|shasum -a 256|sed 's/  -$/  groups/') | diff - <(head -1 "$dir/../../notes/ai-generated/entity-hops/hashes.txt")
