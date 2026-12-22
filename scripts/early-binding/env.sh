#!/bin/bash
set -euo pipefail
umask 077
early_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$early_dir/../second-binding/env.sh"
export PYTHONPATH="$early_dir:$PYTHONPATH"
