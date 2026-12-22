#!/bin/bash
set -euo pipefail
erg_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$erg_dir/../combine-readers/env.sh"
export PYTHONPATH="$erg_dir:$PYTHONPATH"
