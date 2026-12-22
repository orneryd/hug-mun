#!/bin/bash
set -euo pipefail
umask 077
progressive_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$progressive_dir/../matched-volume/env.sh"
export PYTHONPATH="$progressive_dir:$PYTHONPATH"
