#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
bash replay.sh "$1" "$2" "$3" "$4" "$6"
bash paging.sh "$1" "$2" "$4"
bash fiction.sh "$1" "$2" "$4" "$5" "$6"
bash checks.sh "$2" "$4"
