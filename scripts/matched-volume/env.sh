#!/bin/bash
set -euo pipefail
umask 077
volume_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$volume_dir/../subject-clocks/env.sh"
export PYTHONPATH="$volume_dir:$PYTHONPATH"
