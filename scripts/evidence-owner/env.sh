#!/bin/bash
set -euo pipefail
owner_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$owner_dir/../question-event/env.sh"
here=$owner_dir
export PYTHONPATH="$here:$PYTHONPATH"
