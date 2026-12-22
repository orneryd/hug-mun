#!/bin/bash
set -euo pipefail
umask 077
subject_clocks_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$subject_clocks_dir/../event-bridges/env.sh"
export PYTHONPATH="$subject_clocks_dir:$PYTHONPATH"
