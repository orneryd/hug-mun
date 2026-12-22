#!/bin/bash
set -euo pipefail
umask 077
event_bridge_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$event_bridge_dir/../open-evidence/env.sh"
export PYTHONPATH="$event_bridge_dir:$PYTHONPATH"
