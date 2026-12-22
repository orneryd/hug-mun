#!/bin/bash
set -euo pipefail
umask 077
open_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$open_dir/../joint-pages/env.sh"
export PYTHONPATH="$open_dir:$PYTHONPATH"
