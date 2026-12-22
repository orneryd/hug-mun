#!/bin/bash
set -euo pipefail
umask 077
weighted_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$weighted_dir/../facet-paths/env.sh"
export PYTHONPATH="$weighted_dir:$PYTHONPATH"
