#!/bin/bash
set -euo pipefail
combined_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$combined_dir/../evidence-owner/env.sh"
export PYTHONPATH="$combined_dir:$PYTHONPATH"
